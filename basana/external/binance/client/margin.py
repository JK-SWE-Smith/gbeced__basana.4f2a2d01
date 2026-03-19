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
from typing import Any, Dict, List, Optional
import abc
import json

from . import base


class MarginAccount(metaclass=abc.ABCMeta):

    def __init__(self, client: base.BaseClient):
        self._client = client

    @property
    @abc.abstractmethod
    def is_isolated(self) ->bool:
        """TODO: Implement this function"""
        pass


class CrossMarginAccount(MarginAccount):
    @property
    def is_isolated(self) -> bool:
        return False

    async def transfer_from_spot_account(self, asset: str, amount: Decimal) -> dict:
        params: Dict[str, Any] = {
            "asset": asset,
            "amount": amount,
            "type": 1,
        }
        return await self._client.make_request("POST", "/sapi/v1/margin/transfer", send_sig=True, data=params)

    async def transfer_to_spot_account(self, asset: str, amount: Decimal) -> dict:
        params: Dict[str, Any] = {
            "asset": asset,
            "amount": amount,
            "type": 2,
        }
        return await self._client.make_request("POST", "/sapi/v1/margin/transfer", send_sig=True, data=params)

    async def get_account_information(self) -> dict:
        return await self._client.make_request("GET", "/sapi/v1/margin/account", send_sig=True)

    async def create_listen_key(self) -> dict:
        return await self._client.make_request("POST", "/sapi/v1/userDataStream", send_key=True)

    async def keep_alive_listen_key(self, listen_key: str) -> dict:
        params: Dict[str, Any] = {
            "listenKey": listen_key,
        }
        return await self._client.make_request("PUT", "/sapi/v1/userDataStream", send_key=True, data=params)


class IsolatedMarginAccount(MarginAccount):
    @property
    def is_isolated(self) -> bool:
        return True

    async def transfer_from_spot_account(self, asset: str, symbol: str, amount: Decimal) -> dict:
        params: Dict[str, Any] = {
            "asset": asset,
            "symbol": symbol,
            "amount": str(amount),
            "transFrom": "SPOT",
            "transTo": "ISOLATED_MARGIN",
        }
        return await self._client.make_request("POST", "/sapi/v1/margin/isolated/transfer", send_sig=True, data=params)

    async def transfer_to_spot_account(self, asset: str, symbol: str, amount: Decimal) -> dict:
        params: Dict[str, Any] = {
            "asset": asset,
            "symbol": symbol,
            "amount": str(amount),
            "transFrom": "ISOLATED_MARGIN",
            "transTo": "SPOT",
        }
        return await self._client.make_request("POST", "/sapi/v1/margin/isolated/transfer", send_sig=True, data=params)

    async def get_account_information(self) -> dict:
        return await self._client.make_request("GET", "/sapi/v1/margin/isolated/account", send_sig=True)

    async def create_listen_key(self, symbol: str) -> dict:
        params: Dict[str, Any] = {
            "symbol": symbol,
        }
        return await self._client.make_request("POST", "/sapi/v1/userDataStream/isolated", send_key=True, data=params)

    async def keep_alive_listen_key(self, symbol: str, listen_key: str) -> dict:
        params: Dict[str, Any] = {
            "symbol": symbol,
            "listenKey": listen_key,
        }
        return await self._client.make_request("PUT", "/sapi/v1/userDataStream/isolated", send_key=True, data=params)
