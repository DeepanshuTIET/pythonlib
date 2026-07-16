import glob
import os
import sys
import json
import sqlite3
import warnings
from pathlib import Path
from datetime import datetime, timedelta
import glob 
import re
# ==========================================
# DATA LIBRARIES
# ==========================================
import numpy as np
import pandas as pd

# ==========================================
# VISUALIZATION
# ==========================================
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go

# ==========================================
# DISPLAY SETTINGS
# ==========================================
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)
pd.set_option("display.max_rows", 100)

warnings.filterwarnings("ignore")

def read_futures_csv_shubh(path: str,SEP = "||") -> pd.DataFrame:
    """
    Read a CSV saved by the futures pipeline.
    Returns clean MultiIndex DataFrame — same structure as when it was saved.
 
    Usage:
        df = read_futures_csv("cl_outrights_1min.csv")
        df = read_futures_csv("cl_spreads_1min.csv")
    """
    path = Path(path)
 
    # Read metadata from first comment line
    with open(path, encoding="utf-8") as f:
        meta_line = f.readline().strip()   # "#meta:1min||contract_num||field"
 
    parts  = meta_line.lstrip("#meta:").split(SEP)
    col_l0 = parts[1] if len(parts) > 1 else "contract_num"
    col_l1 = parts[2] if len(parts) > 2 else "field"
 
    # Read CSV — skip the #meta comment line
    df = pd.read_csv(path, index_col=0, parse_dates=True, comment="#")
    df.index = pd.to_datetime(df.index, utc=True)
    df.index.name = "timestamp"
 
    # Restore MultiIndex columns: "c1||weighted_mid" → ("c1", "weighted_mid")
    tuples = [tuple(col.split(SEP)) for col in df.columns]
    df.columns = pd.MultiIndex.from_tuples(tuples, names=[col_l0, col_l1])
    df.index = df.index.tz_localize(None)
    return df


def calculate_dynamic_butterflies(df):
    """
    Calculates dynamic butterfly spreads from a MultiIndex DataFrame of outrights.
    Assumes Level 0 represents the sequential outrights (c1, c2, ...)
    Assumes Level 1 contains 'contract' and 'weighted_mid'.
    """
    
    # 1. Dynamically extract and sort Level 0 columns
    # We use regex to pull the integer so that 'c10' sorts after 'c9', not 'c1'
    c_levels = list(set(df.columns.get_level_values(0)))
    c_levels = sorted(c_levels, key=lambda x: int(re.search(r'\d+', x).group()))
    
    # Check if we have enough outrights to form at least one butterfly
    if len(c_levels) < 3:
        raise ValueError("Need at least 3 outright columns to calculate a butterfly.")
        
    bf_frames = []
    
    # 2. Iterate to create butterflies (N outrights -> N-2 butterflies)
    for i in range(len(c_levels) - 2):
        leg1 = c_levels[i]
        leg2 = c_levels[i+1]
        leg3 = c_levels[i+2]
        
        # Determine the name of the new top-level column (e.g., 'bf_c1')
        bf_col_name = f"bf_{leg1}"
        
        # 3. Calculate Butterfly Price (Long Leg1 - 2*Short Leg2 + Long Leg3)
        bf_mid = (
            df[(leg1, 'weighted_mid')] 
            - 2 * df[(leg2, 'weighted_mid')] 
            + df[(leg3, 'weighted_mid')]
        )
        
        # 4. Concatenate Contract Names dynamically (e.g., WTCL-LCOH0_WTCL-LCOJ0_WTCL-LCOK0)
        # Using .str.cat is the safest method in pandas to join strings, handling potential NaNs gracefully
        bf_contract = df[(leg1, 'contract')].str.cat(
            [df[(leg2, 'contract')], df[(leg3, 'contract')]], 
            sep='_'
        )
        
        # 5. Build a temporary DataFrame for this specific butterfly to maintain MultiIndex structure
        temp_df = pd.DataFrame({
            (bf_col_name, 'contract'): bf_contract,
            (bf_col_name, 'weighted_mid'): bf_mid
        }, index=df.index)
        
        bf_frames.append(temp_df)
        
    # 6. Concatenate all butterfly DataFrames together along the columns (axis=1)
    bf_df = pd.concat(bf_frames, axis=1)
    
    return bf_df



def split_by_roll_period(df, product='BRENT'):
    """
    Dynamically splits a DatetimeIndexed DataFrame into pre, during, and post roll periods.
    Adjusts the business day windows based on the product provided.
    """
    if not isinstance(df.index, pd.DatetimeIndex):
        raise ValueError("The DataFrame index must be a DatetimeIndex.")
        
    # 1. Product-Specific Logic: Define Roll Windows
    product_clean = str(product).upper().strip()
    
    if product_clean in ['BRENT', 'LCO']:
        # Your custom rules for Brent
        pre_end_bday = 12
        during_end_bday = 18
        
    elif product_clean in ['WTCL', 'CL', 'WTI']:
        # Because WTI expires 3 business days before Brent, you might want 
        # its roll period to start/end earlier. 
        # I'm keeping your 12 and 18 rule here, but you can easily tweak it 
        # (e.g., make it 9 and 15) without breaking the Brent logic.
        pre_end_bday = 12  
        during_end_bday = 18
        
    else:
        # Default fallback if an unknown product is passed
        pre_end_bday = 12
        during_end_bday = 18

    # 2. Handle Timezones safely for date mapping
    if df.index.tz is not None:
        dates_normalized = df.index.tz_convert(None).normalize()
    else:
        dates_normalized = df.index.normalize()
        
    # 3. Generate a continuous business day calendar for the data's entire range
    start_date = dates_normalized.min().replace(day=1)
    end_date = dates_normalized.max() + pd.offsets.MonthEnd(0)
    all_bdays = pd.bdate_range(start=start_date, end=end_date)
    
    # 4. Calculate the N-th business day of the month for the calendar
    bday_df = pd.DataFrame(index=all_bdays)
    bday_df['bday_of_month'] = bday_df.groupby([bday_df.index.year, bday_df.index.month]).cumcount() + 1
    
    # 5. Map the calculated business days back to the original DataFrame
    temp_series = pd.Series(dates_normalized).map(bday_df['bday_of_month']).values
    #temp_series = pd.Series(temp_series).ffill().values
    
    # 6. Create the masks using the DYNAMIC product thresholds
    is_pre = temp_series <= pre_end_bday
    is_during = (temp_series > pre_end_bday) & (temp_series <= during_end_bday)
    is_post = temp_series > during_end_bday
    
    # 7. Split the dataframe
    df_pre = df.iloc[is_pre].copy()
    df_during = df.iloc[is_during].copy()
    df_post = df.iloc[is_post].copy()
    
    return df_pre, df_during, df_post




def plot_two_cols_normalized(df, col1, col2):
    plt.figure(figsize=(10, 5))
    
    # Normalize and plot the first column
    norm1 = (df[col1] - df[col1].mean()) / df[col1].std()
    norm1.plot(label=col1)
    
    # Normalize and plot the second column
    norm2 = (df[col2] - df[col2].mean()) / df[col2].std()
    norm2.plot(label=col2)
    
    # Add a zero-line to easily see when they are above/below average
    plt.axhline(0, color='black', linestyle='--', alpha=0.5)
    
    plt.title(f'Normalized Comparison: {col1} vs {col2}')
    plt.legend()
    plt.show()

# --- Example Usage ---
# df_wti_pre, df_wti_during, df_wti_post = split_by_roll_period(wti_dataframe, product='WTCL')
# df_brent_pre, df_brent_during, df_brent_post = split_by_roll_period(brent_dataframe, product='BRENT')