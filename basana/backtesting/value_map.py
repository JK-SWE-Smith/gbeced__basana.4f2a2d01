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
from typing import Dict
import itertools


from basana.backtesting import config
from basana.core import helpers


ZERO = Decimal(0)
ValueMapDict = Dict[str, Decimal]


class ValueMap(ValueMapDict):

    def prune(self):
        """Removes zero-valued entries from the map."""
        keys_to_remove = [k for k, v in self.items() if v == ZERO]
        for key in keys_to_remove:
            del self[key]

    def truncate(self, config: config.Config):
        """Truncates decimal values to the configured precision."""
        for key in self:
            self[key] = helpers.truncate_decimal(self[key], config.decimal_places)

    def __add__(self, other: ValueMapDict) -> 'ValueMap':
        """Returns a new ValueMap with the sum of corresponding values."""
        return self._apply_op(other, lambda a, b: a + b)

    def __iadd__(self, other: ValueMapDict) -> 'ValueMap':
        """Adds other values to this map in-place."""
        self._apply_op_inplace(other, lambda a, b: a + b)
        return self

    def __radd__(self, other: ValueMapDict) -> 'ValueMap':
        """Returns a new ValueMap with the sum (reverse addition)."""
        return self._apply_op(other, lambda a, b: b + a)

    def __sub__(self, other: ValueMapDict) -> 'ValueMap':
        """Returns a new ValueMap with the difference of corresponding values."""
        return self._apply_op(other, lambda a, b: a - b)

    def __isub__(self, other: ValueMapDict) -> 'ValueMap':
        """Subtracts other values from this map in-place."""
        self._apply_op_inplace(other, lambda a, b: a - b)
        return self

    def __rsub__(self, other: ValueMapDict) -> 'ValueMap':
        """Returns a new ValueMap with the difference (reverse subtraction)."""
        return self._apply_op(other, lambda a, b: b - a)

    def __mul__(self, other: ValueMapDict) -> 'ValueMap':
        """Returns a new ValueMap with the product of corresponding values."""
        return self._apply_op(other, lambda a, b: a * b)

    def __imul__(self, other: ValueMapDict) -> 'ValueMap':
        """Multiplies this map by other values in-place."""
        self._apply_op_inplace(other, lambda a, b: a * b)
        return self

    def __rmul__(self, other: ValueMapDict) -> 'ValueMap':
        """Returns a new ValueMap with the product (reverse multiplication)."""
        return self._apply_op(other, lambda a, b: b * a)

    def __truediv__(self, other: ValueMapDict) -> 'ValueMap':
        """Returns a new ValueMap with the quotient of corresponding values."""
        return self._apply_op(other, lambda a, b: a / b)

    def __itruediv__(self, other: ValueMapDict) -> 'ValueMap':
        """Divides this map by other values in-place."""
        self._apply_op_inplace(other, lambda a, b: a / b)
        return self

    def __rtruediv__(self, other: ValueMapDict) -> 'ValueMap':
        """Returns a new ValueMap with the quotient (reverse division)."""
        return self._apply_op(other, lambda a, b: b / a)

    def _apply_op(self, other, op):
        """Applies an operation between two ValueMaps and returns a new ValueMap."""
        ret = ValueMap()
        all_keys = set(self.keys()) | set(other.keys())
        for key in all_keys:
            self_val = self.get(key, ZERO)
            other_val = other.get(key, ZERO)
            result = op(self_val, other_val)
            if result != ZERO:
                ret[key] = result
        return ret

    def _apply_op_inplace(self, other, op):
        """Applies an operation to this map in-place with values from another map."""
        all_keys = set(self.keys()) | set(other.keys())
        keys_to_remove = []
        for key in all_keys:
            self_val = self.get(key, ZERO)
            other_val = other.get(key, ZERO)
            result = op(self_val, other_val)
            if result == ZERO:
                keys_to_remove.append(key)
            else:
                self[key] = result
        for key in keys_to_remove:
            del self[key]
