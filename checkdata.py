import pandas as pd


def checkdata2(df1: pd.DataFrame, df2: pd.DataFrame) -> pd.DataFrame:
    """
    So sánh hai DataFrame và trả về các dòng không khớp.

    - 'mv'  : dòng chỉ có trong df1 (left_only)
    - 'raw' : dòng chỉ có trong df2 (right_only)

    Parameters
    ----------
    df1 : DataFrame  — nguồn MV
    df2 : DataFrame  — nguồn RAW

    Returns
    -------
    DataFrame chứa cột '_merge' đã được đổi nhãn thành 'mv' / 'raw'
    """
    df = df1.merge(df2, how="outer", indicator=True)
    df = df[df["_merge"] != "both"].copy()
    df["_merge"] = df["_merge"].astype(str).replace({"right_only": "raw", "left_only": "mv"})
    return df
