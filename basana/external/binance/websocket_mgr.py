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

from typing import cast, Callable, Optional

import aiohttp

from . import client, order_book, order_book_diff, trades, user_data, websockets as binance_ws, klines
from basana.core import bar, dispatcher, websockets as core_ws
from basana.core.pair import Pair


class WebsocketManager:

    def __init__(self, dispatcher: dispatcher.EventDispatcher, api_client:
        client.APIClient, session: Optional[aiohttp.ClientSession]=None,
        config_overrides: dict={}):
        self._dispatcher = dispatcher
        self._api_client = api_client
        self._session = session
        self._config_overrides = config_overrides
        self._ws_client: Optional[binance_ws.WebSocketClient] = None

    def subscribe_to_bar_events(self, pair: Pair, interval: str,
        event_handler: bar.BarEventHandler):
        channel = binance_ws.KlinesChannel(pair, interval)
        self._subscribe_to_ws_channel_events(channel, None, event_handler)

    def subscribe_to_order_book_events(self, pair: Pair, event_handler:
        order_book.PartialOrderBookEventHandler, depth: int=10, interval:
        int=1000):
        channel = binance_ws.DepthChannel(pair, depth, interval)
        self._subscribe_to_ws_channel_events(channel, None, event_handler)

    def subscribe_to_order_book_diff_events(self, pair: Pair, event_handler:
        order_book_diff.OrderBookDiffEventHandler, interval: int=1000):
        channel = binance_ws.DiffDepthChannel(pair, interval)
        self._subscribe_to_ws_channel_events(channel, None, event_handler)

    def subscribe_to_trade_events(self, pair: Pair, event_handler: trades.
        TradeEventHandler):
        channel = binance_ws.TradeChannel(pair)
        self._subscribe_to_ws_channel_events(channel, None, event_handler)

    def subscribe_to_user_data_events(self, channel: binance_ws.Channel,
        event_src_factory: Callable[[core_ws.WebSocketClient], core_ws.
        ChannelEventSource], event_handler: user_data.UserDataEventHandler):
        self._subscribe_to_ws_channel_events(channel, event_src_factory, event_handler)

    def subscribe_to_order_events(self, channel: binance_ws.Channel,
        event_src_factory: Callable[[core_ws.WebSocketClient], core_ws.
        ChannelEventSource], event_handler: user_data.OrderEventHandler):
        self._subscribe_to_ws_channel_events(channel, event_src_factory, event_handler)

    def _subscribe_to_ws_channel_events(self, channel: binance_ws.Channel,
        event_src_factory: Callable[[core_ws.WebSocketClient], core_ws.
        ChannelEventSource], event_handler: dispatcher.EventHandler):
        ws_client = self._get_ws_client()
        if event_src_factory is not None:
            event_src = event_src_factory(ws_client)
        else:
            event_src = channel.create_event_source(ws_client)
        self._dispatcher.subscribe(event_src, event_handler)

    def _get_ws_client(self) ->binance_ws.WebSocketClient:
        if self._ws_client is None:
            self._ws_client = binance_ws.WebSocketClient(
                self._api_client, self._session, self._config_overrides
            )
        return self._ws_client
