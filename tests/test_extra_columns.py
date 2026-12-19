import pandas as pd
import pytest

from src.data.extra_columns import get_data_with_extra_columns


def split(pickups, minutes):
    pickup = pd.to_datetime(pickups)
    return pd.DataFrame({"tpep_pickup_datetime": pickup,
                         "tpep_dropoff_datetime": pickup + pd.to_timedelta(minutes, unit="min"),
                         "pulocationid": [1] * len(pickup)})


def write(tmp_path, train, test):
    train.to_parquet(tmp_path / "train.parquet", index=False)
    test.to_parquet(tmp_path / "test.parquet", index=False)


def test_adds_hour_weekday_and_duration_and_keeps_every_column_and_row(tmp_path):
    # 2022-05-24 is a Tuesday (1), 2022-05-30 a Monday (0)
    write(tmp_path, split(["2022-05-24 08:10", "2022-05-24 23:59"], [12.5, 30]), split(["2022-05-30 00:05"], [7]))
    train, validation = get_data_with_extra_columns(tmp_path).get_train_validation()
    assert train.hour.tolist() == [8, 23] and train.weekday.tolist() == [1, 1]
    assert train.duration_min.tolist() == [12.5, 30.0]
    assert validation.hour.tolist() == [0] and validation.weekday.tolist() == [0]
    assert validation.duration_min.tolist() == [7.0]
    assert "pulocationid" in train.columns and len(train) == 2 and len(validation) == 1


def test_raises_when_train_and_validation_overlap(tmp_path):
    write(tmp_path, split(["2022-05-26 10:00"], [5]), split(["2022-05-25 10:00"], [5]))
    with pytest.raises(ValueError, match="overlap"):
        get_data_with_extra_columns(tmp_path).get_train_validation()


def test_raises_when_a_file_is_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        get_data_with_extra_columns(tmp_path).get_train_validation()
