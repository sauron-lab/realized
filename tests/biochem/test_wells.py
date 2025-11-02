import pytest
from hypothesis import given, strategies as st

from realized.biochem.wells import Well, ValueIllegalError

# Strategy for generating Well subclasses with arbitrary plate sizes
@st.composite
def well_subclass_strategy(draw):
    n_rows = draw(st.integers(min_value=1, max_value=26))  # Limiting to 26 for letter representation
    n_cols = draw(st.integers(min_value=1, max_value=100))

    class TestWell(Well):
        _n_rows = n_rows
        _n_cols = n_cols

    return TestWell

# Strategy for generating valid row and column values based on the Well subclass
@st.composite
def well_position_strategy(draw, WellSubclass):
    row = draw(st.integers(min_value=1, max_value=WellSubclass._n_rows))
    col = draw(st.integers(min_value=1, max_value=WellSubclass._n_cols))
    return row, col

@given(WellSubclass=well_subclass_strategy())
def test_well_creation_from_rc(WellSubclass):
    row, col = well_position_strategy(WellSubclass).example()
    well = WellSubclass.from_rc(row, col)
    assert well.row == row
    assert well.col == col

@given(WellSubclass=well_subclass_strategy())
def test_well_creation_from_index(WellSubclass):
    max_index = WellSubclass._n_rows * WellSubclass._n_cols
    index = st.integers(min_value=1, max_value=max_index).example()
    well = WellSubclass.from_index(index)
    assert well.index == index

@given(WellSubclass=well_subclass_strategy())
def test_well_as_str(WellSubclass):
    row, col = well_position_strategy(WellSubclass).example()
    well = WellSubclass.from_rc(row, col)
    well_str = well.as_str
    well_from_str = WellSubclass.from_str(well_str)
    assert well_from_str.row == row
    assert well_from_str.col == col

@given(WellSubclass=well_subclass_strategy())
def test_well_as_rc(WellSubclass):
    row, col = well_position_strategy(WellSubclass).example()
    well = WellSubclass.from_rc(row, col)
    assert well.as_rc == (row, col)

@given(WellSubclass=well_subclass_strategy())
def test_well_index(WellSubclass):
    row, col = well_position_strategy(WellSubclass).example()
    well = WellSubclass.from_rc(row, col)
    index = well.index
    well_from_index = WellSubclass.from_index(index)
    assert well_from_index.row == row
    assert well_from_index.col == col

@given(WellSubclass=well_subclass_strategy())
def test_well_letter(WellSubclass):
    row, col = well_position_strategy(WellSubclass).example()
    well = WellSubclass.from_rc(row, col)
    letter = well.letter
    well_from_letter = WellSubclass.from_str(f"{letter}{col}")
    assert well_from_letter.row == row

@given(WellSubclass=well_subclass_strategy())
def test_well_out_of_bounds_row(WellSubclass):
    row = st.integers(min_value=WellSubclass._n_rows + 1, max_value=100).example()
    col = st.integers(min_value=1, max_value=WellSubclass._n_cols).example()
    with pytest.raises(ValueIllegalError):
        WellSubclass.from_rc(row, col)

@given(WellSubclass=well_subclass_strategy())
def test_well_out_of_bounds_col(WellSubclass):
    row = st.integers(min_value=1, max_value=WellSubclass._n_rows).example()
    col = st.integers(min_value=WellSubclass._n_cols + 1, max_value=100).example()
    with pytest.raises(ValueIllegalError):
        WellSubclass.from_rc(row, col)
