# Basana
#
# Copyright 2022 Gabriel Martin Becedillas Ruiz
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from decimal import Decimal
from typing import Any, Awaitable, Callable, List, Optional, Tuple
import asyncio
import datetime
import logging

from basana.core import dt, event, logs, pair


logger = logging.getLogger(__name__)


class InvalidBar(Exception):
    pass


class Bar:
    """
    A Bar, also known as candlestick or OHLC, is the summary of the trading activity in a given period.

    :param datetime: The beginning of the period. It must have timezone information set.
    :param pair: The trading pair.
    :param open: The opening price.
    :param high: The highest traded price.
    :param low: The lowest traded price.
    :param close: The closing price.
    :param volume: The volume traded.
    :param duration: The duration of the trading period.
    """

    def __init__(
            self, begin: datetime.datetime, pair: pair.Pair,
            open: Decimal, high: Decimal, low: Decimal, close: Decimal, volume: Decimal,
            duration: datetime.timedelta
    ):
        if high < low:
            raise InvalidBar(f"high < low on {begin}")
        elif high < open:
            raise InvalidBar(f"high < open on {begin}")
        elif high < close:
            raise InvalidBar(f"high < close on {begin}")
        elif low > open:
            raise InvalidBar(f"low > open on {begin}")
        elif low > close:
            raise InvalidBar(f"low > close on {begin}")

        #: The beginning of the period.
        self.begin = begin
        #: The trading pair.
        self.pair = pair
        #: The opening price.
        self.open = open
        #: The highest traded price.
        self.high = high
        #: The lowest traded price.
        self.low = low
        #: The closing price.
        self.close = close
        #: The volume traded.
        self.volume = volume
        #: The duration.
        self.duration = duration

    @property
    def datetime(self):
        return self.begin


class BarEvent(event.Event):
    """An event for :class:`Bar` instances.

    :param when: The datetime when the event occurred. It must have timezone information set.
    :param bar: The bar.
    """

    def __init__(self, when: datetime.datetime, bar: Bar):
        super().__init__(when)

        #: The bar.
        self.bar = bar


class RealTimeTradesToBar(event.FifoQueueEventSource, event.Producer):
    def __init__(self, pair: pair.Pair, bar_duration: int, skip_first_bar: bool = True, flush_delay: float = 0.5):
        assert bar_duration > 0
        assert flush_delay >= 0
        super().__init__(producer=self)
        self._pair = pair
        self._bar_duration = bar_duration
        self._trades: List[Tuple[datetime.datetime, Decimal, Decimal]] = []
        self._skip_first_bar = skip_first_bar
        self._next_trade_ge: Optional[datetime.datetime] = None
        self._flush_delay = flush_delay

    def on_error(self, error: Any):
        logger.error(error)

    def push_trade(self, when: datetime.datetime, price: Decimal, amount: Decimal):
        # Trades must arrive in order.
        if self._next_trade_ge and when < self._next_trade_ge:
            self.on_error(logs.StructuredMessage(
                "Trade pushed out of order", last=self._next_trade_ge, current=when, pair=self._pair
            ))
            return

        self._trades.append((when, price, amount))
        self._next_trade_ge = when

    def _flush(self, begin: datetime.datetime, end: datetime.datetime):
        # Filter trades within the time range [begin, end]
        trades_in_range = []
        remaining_trades = []
        for trade in self._trades:
            if begin <= trade[0] <= end:
                trades_in_range.append(trade)
            else:
                remaining_trades.append(trade)
    
        # Update the trades list to keep only unprocessed trades
        self._trades = remaining_trades
    
        # Skip if no trades in this period
        if not trades_in_range:
            return
    
        # Calculate bar values from trades
        open_price = trades_in_range[0][1]  # Opening price is the first trade's price
        close_price = trades_in_range[-1][1]  # Closing price is the last trade's price
        high_price = max(trade[1] for trade in trades_in_range)  # Highest price
        low_price = min(trade[1] for trade in trades_in_range)  # Lowest price
        volume = sum(trade[2] for trade in trades_in_range)  # Total volume
    
        # Create the bar
        bar = Bar(
            begin, self._pair, open_price, high_price, low_price, close_price, volume,
            datetime.timedelta(seconds=self._bar_duration)
        )
    
        # Push the bar event
        self.push(BarEvent(end, bar))

    async def main(self):
        now = dt.utc_now()
        begin = now - datetime.timedelta(seconds=now.timestamp() % self._bar_duration)
        end = begin + datetime.timedelta(seconds=self._bar_duration, milliseconds=-1)
        while True:
            sleep_time = (end - dt.utc_now()).total_seconds() + self._flush_delay
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
            self._flush(begin, end)
            begin += datetime.timedelta(seconds=self._bar_duration)
            end += datetime.timedelta(seconds=self._bar_duration)


BarEventHandler = Callable[[BarEvent], Awaitable[Any]]
