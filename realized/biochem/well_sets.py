# SPDX-FileCopyrightText: Copyright 2020-2024, Contributors to Realized
# SPDX-PackageHomePage: https://github.com/dmyersturnbull/realized
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import abc
import typing
from collections import NamedTuple
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import Self, ClassVar, TypeVar, Generic

import regex
from pocketutils import KeyReusedError

from realized._core import Model, NullableInt, NULL_INT
from realized.biochem.wells import Well
from realized.errors import RealizedParseError

__all__ = ["WellSet"]
REGEX = regex.compile(
    r""" *([A-H]+[0-9]+) *(?:(-|\*|\.{3}) *([A-H]+[0-9]+))? *""",
    flags=regex.V1
)
W = TypeVar("W", bound=Well)


class Coordinate(NamedTuple):
    row: int
    col: int


class CoordinatePair(NamedTuple):
    start: Coordinate
    end: Coordinate


def simple_range(a: str, b: str, typ: type[Well]) -> Iterator[W]:
    """
    Generates wells in a simple range (same row or same column).

    Args:
        a: Starting well label.
        b: Ending well label.
        typ: Well type.

    Yields:
        Wells in the specified range.

    Raises:
        RealizedParseError: If the range is not simple.
    """
    ar, ac = typ.from_str(a).as_rc
    br, bc = typ.from_str(b).as_rc
    if ar == br:
        for c in range(ac, bc + 1):
            yield typ.from_rc(ar, c)
    elif ac == bc:
        for r in range(ar, br + 1):
            yield typ.from_rc(r, ac)
    else:
        msg = f"{a}-{b} is not a simple range"
        raise RealizedParseError(msg)


def block_range(a: str, b: str, typ: type[Well]) -> Iterator[W]:
    """
    Generates wells in a rectangular block.

    Args:
        a: Starting well label.
        b: Ending well label.
        typ: Well type.

    Yields:
        Wells in the specified block.
    """
    ar, ac = typ.from_str(a).as_rc
    br, bc = typ.from_str(b).as_rc
    for r in range(ar, br + 1):
        for c in range(ac, bc + 1):
            yield typ.from_rc(r, c)


def traversal_range(a: str, b: str, typ: type[Well]) -> Iterator[W]:
    """
    Generates wells in a traversal order.

    Args:
        a: Starting well label.
        b: Ending well label.
        typ: Well type.

    Yields:
        Wells in the specified traversal order.
    """
    ai = typ.from_str(a).index
    bi = typ.from_str(b).index
    for i in range(ai, bi + 1):
        yield typ.from_index(i)


@dataclass(slots=True, frozen=True, order=True, init=False)
class WellSet(Model, Generic[W], metaclass=abc.ABCMeta):
    """
    Represents a set of wells in a microplate.
    """

    _original: list[W]
    _sorted: list[W] = field(init=False)
    _n_rows: ClassVar[int]
    _n_cols: ClassVar[int]

    def __init__(self: Self, wells: Sequence[W]) -> None:
        """
        Initializes a WellSet with a sequence of wells.

        Args:
            wells: Sequence of wells.

        Raises:
            KeyReusedError: If there are duplicate wells.
        """
        delta = set(self._original).symmetric_difference(set(wells))
        if len(delta) > 0:
            raise KeyReusedError(
                f"Well range contains duplicate wells {delta}",
                keys=frozenset([str(w) for w in delta])
            )
        self._sorted = list(sorted(wells))

    @classmethod
    def well_type(cls: type[Self]) -> type[W]:
        """
        Returns the type of wells in the set.
        """
        return typing.get_args(cls)[0]

    @classmethod
    def from_str(cls: type[Self], v: str) -> Self:
        """
        Creates a WellSet from a string representation.

        Args:
            v: String representation of the well set.

        Returns:
            A new WellSet instance.

        Raises:
            RealizedParseError: If the string is not a valid well expression.
        """
        wells = []
        for txt in v.split(","):
            try:
                wells += cls._parse(txt)
            except RealizedParseError as e:
                raise RealizedParseError(f"'{txt}' is not a valid well expression", value=v) from e
        return cls(wells)

    def __bool__(self: Self) -> bool:
        return not self.is_empty

    def __len__(self: Self) -> int:
        return len(self._original)

    def __iter__(self: Self) -> Iterator[W]:
        return iter(self._original)

    @property
    def as_str(self: Self) -> str:
        """
        Returns the string representation of the well set.

        Example:

          ```python

          ```
        """
        wells: Self = self._sorted
        if self.is_empty:
            return ""
        if self.as_single:
            return wells[0].as_str
        if self.as_row or self.as_col:
            return f"{wells[0]}-{wells[-1]}"
        if self.as_block:
            return f"{wells[0]}*{wells[-1]}"
        if self.as_sequence:
            return f"{wells[0]}...{wells[-1]}"
        return ",".join(wells)

    @property
    def wells(self: Self) -> Sequence[W]:
        return list(self._original)

    @property
    def sorted(self: Self) -> Self:
        """
        Returns a sorted WellSet.
        """
        return self.__class__(self._sorted, self._sorted)

    @property
    def is_empty(self: Self) -> bool:
        return len(self._sorted) == 0

    @property
    def as_single(self: Self) -> Coordinate | None:
        """
        Returns the coordinate if the set contains a single well.
        """
        if len(self._sorted) == 1:
            return self._sorted[0].as_rc
        return None

    @property
    def as_row(self: Self) -> NullableInt:
        """
        Returns the row if the set forms a single row.
        """
        w0 = None
        for w in self._sorted:
            if w0 is not None and w.row != w0.row:
                return NULL_INT
            if w0 is not None and w.col != w0.col + 1:
                return NULL_INT
            w0 = w
        return NullableInt.of(w0.row)

    @property
    def as_col(self: Self) -> NullableInt:
        """
        Returns the column if the set forms a single column.
        """
        w0 = None
        for w in self._sorted:
            if w0 is not None and w.col != w0.col:
                return NULL_INT
            if w0 is not None and w.row != w0.row + 1:
                return NULL_INT
            w0 = w
        return NullableInt.of(w0.col)

    @property
    def as_sequence(self: Self) -> CoordinatePair | None:
        """
        Returns the coordinate pair if the set forms a sequence.
        """
        w00 = (-1, -1)
        w0 = None
        for w in self._sorted:
            if w0 is None:
                w00 = w.as_rc
            if w0 is not None and w.index != w0.index + 1:
                return None
            w0 = w
        return CoordinatePair(w00, w0.as_rc)

    @property
    def as_block(self: Self) -> CoordinatePair | None:
        """
        Returns the coordinate pair if the set forms a block.
        """
        wells = self._sorted
        w00 = wells[0].row
        w01 = wells[-1].row
        w10 = wells[0].col
        w11 = wells[-1].col
        if len(wells) != (w01 - w00) * (w11 - w10):
            return None
        actual: set[tuple[int, int]] = {(w.row, w.col) for w in wells}
        for r in range(w00, w01 + 1):
            for c in range(w10, w11 + 1):
                if (r, c) not in actual:
                    return None
        return CoordinatePair(wells[0].as_rc, wells[-1].as_rc)

    @classmethod
    def _parse(cls: type[Self], v: str) -> Iterator[W]:
        match = REGEX.fullmatch(v)
        if match is None:
            msg = f"'{v}' is not a valid well expression"
            raise RealizedParseError(msg, value=v)
        a, x, b = match.group(1), match.group(2), match.group(3)
        if x is None:
            return cls.well_type.from_str(a)
        elif x == "-":
            return simple_range(a, b, cls.well_type)
        elif x == "*":
            return block_range(a, b, cls.well_type)
        elif x == "...":
            return traversal_range(a, b, cls.well_type)
        msg = f"'{x}' is not a valid range operator"
        raise RealizedParseError(msg, value=v)

    @property
    def _json_data(self: Self) -> JsonType:
        return [ well.as_str for well in self]
