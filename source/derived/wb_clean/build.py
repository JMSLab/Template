import argparse
import tomllib
import pandas as pd
from source.lib.SaveData import SaveData
from pathlib import Path


def Main():
    in_dir  = Path("datastore/raw/world_bank/orig")
    out_dir = Path("output/derived/wb_clean")

    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="full")
    mode = parser.parse_args().mode

    with open("source/derived/wb_clean/wb_clean.toml", "rb") as f:
        config = tomllib.load(f)
    if mode == "dev":
        config.update(config.pop("dev", {}))

    df = PrepareData(in_dir, config.get("nrows"))
    SaveData(
        df=df,
        keys=["countryname"],
        out_file=out_dir / "gdp_education.csv",
        log_file=out_dir / "gdp_education.log",
        append=False,
        sortbykey=True,
    )


def PrepareData(in_dir, nrows):
    gdp_df = pd.read_csv(
        in_dir / "API_NY.GDP.PCAP.CD_DS2_en_csv_v2_1740213.csv", header=2, nrows=nrows
    )

    gdp_df = gdp_df[["Country Name", "2010"]]
    gdp_df.rename(columns={"Country Name": "countryname", "2010": "gdp_2010"}, inplace=True)

    educ_df = pd.read_csv(
        in_dir / "API_SE.XPD.TOTL.GD.ZS_DS2_en_csv_v2_1740282.csv", header=2, nrows=nrows
    )

    educ_df = educ_df[["Country Name", "2010"]]
    educ_df.rename(columns={"Country Name": "countryname", "2010": "education_exp_2010"}, inplace=True)

    gdp_and_educ = pd.merge(gdp_df, educ_df, on=["countryname"])

    return gdp_and_educ


if __name__ == "__main__":
    Main()
