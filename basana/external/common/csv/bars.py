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
from typing import Sequence
import datetime

from basana.core import pair, event, bar
from basana.core.event_sources import csv


from decimal import Decimal
from typing import Sequence
import datetime

from basana.core import pair, event, bar
from basana.core.event_sources import csv


class RowParser(csv.RowParser):

    def __init__(self, pair: pair.Pair, tzinfo: datetime.tzinfo, timedelta: datetime.timedelta):
        super().__init__()
        self._pair = pair
        self._tzinfo = tzinfo
        self._timedelta = timedelta

    def parse_row(self, row_dict: dict) -> Sequence[event.Event]:
        # Parse the datetime from the row
        dt = datetime.datetime.fromisoformat(row_dict["date"]).replace(tzinfo=self._tzinfo)
        
        # Create a bar event from the OHLCV data
        bar_event = bar.Bar(
            dt=dt,
            pair=self._pair,
            open=Decimal(str(row_dict["open"])),
            high=Decimal(str(row_dict["high"])),
            low=Decimal(str(row_dict["low"])),
            close=Decimal(str(row_dict["close"])),
            volume=Decimal(str(row_dict["volume"])),
            timedelta=self._timedelta
        )
        
        return [bar_event]
