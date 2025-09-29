import streamlit as st
import pandas as pd
import snowflake.connector
from datetime import datetime

# ----------------------------
# Snowflake Connection Class
# ----------------------------

EMAIL = None

class Snowflake:
    def __init__(self, creds):
        """
        Initialize the Snowflake connection using provided credentials.
        """
        try:
            self.conn = snowflake.connector.connect(**creds)
        except Exception as e:
            st.error(f"Failed to connect to Snowflake: {e}")
            self.conn = None
 
    def __del__(self):
        """
        Ensure the Snowflake connection is closed when the object is destroyed.
        """
        if hasattr(self, 'conn') and self.conn:
            self.conn.close()
 
    def query(self, sql: str) -> pd.DataFrame:
        """
        Execute a SQL query and return the results as a pandas DataFrame.
        """
        if not self.conn:
            st.error("Snowflake connection is not established.")
            return pd.DataFrame()
 
        try:
            return pd.read_sql(sql, con=self.conn)
        except snowflake.connector.errors.ProgrammingError as e:
            st.error(f"An error occurred while executing the query: {e}")
            return pd.DataFrame()
        except Exception as e:
            st.error(f"Unexpected error: {e}")
            return pd.DataFrame()
 
# ----------------------------
# Caching the Snowflake Connection
# ----------------------------
 
@st.cache_resource
def get_snowflake_connection():
    """
    Create and cache the Snowflake connection.
    """
    creds = {
        "user": st.secrets["uname"],
        "password": st.secrets["password"],
        "role": st.secrets["role"],
        "account": st.secrets["account"],
        "warehouse": st.secrets["warehouse"],
        "database": st.secrets["database"],
        "schema": st.secrets["schema"],
        "authenticator": st.secrets["authenticator"],
    }
    return Snowflake(creds)
 
# ----------------------------
# Queries
# ----------------------------

@st.cache_data
def run_latest_dma_date_query(_sf):
    """
    Queries DMA table for the latest available chart week.
    """
    sql = """
        """
    return _sf.query(sql)


@st.cache_data
def run_distinct_dma_query(_sf, week):
    """
    Queries DMA table for distinct DMAs for the latest available chart week.
    """
    sql = f"""
        """
    return _sf.query(sql)


@st.cache_data
def run_consolidated_query(_sf, clauses, week):
    """
    Queries DMA table chart positions for each song and consolidates each chart into one row.
    """
    sql = f"""
        """
    return _sf.query(sql)


@st.cache_data
def run_ranking_charts_query(_sf, week):
    """
    Queries DMA table for how many DMAs each single is charting on.
    """
    sql = f"""
        """
    return _sf.query(sql)

# ----------------------------
# Query Manager Functions
# ----------------------------

def get_pivoted_data(_sf, week):
    try:
        df = run_distinct_dma_query(_sf, week)
        dmas = df['DMA'].tolist()

        if not dmas:
            st.warning("No DMAs found in the 'joined_dma_charts' table. " \
            "Please ensure the table has data and the 'DMA' column exists.")
            return pd.DataFrame() # Returns empty DataFrame
        
    except Exception as e:
        st.error(f"Error fetching distinct DMAs: {e}")
        return pd.DataFrame()

    chart_aliases = {
        "SPOTIFY_TOP_SONGS_DMA_RANK": "STS Rank",
        "SPOTIFY_PULSE_SONGS_DMA_RANK": "SP Rank",
        "SHAZAM_DMA_RANK": "S Rank"
    }
    
    clauses = [f"MAX(CASE WHEN DMA = '{dma}' THEN \"{name}\" END) AS \"{dma} ({alias})\""
               for dma in sorted(dmas)
               for name, alias in chart_aliases.items()]
    
    try:
        df = run_consolidated_query(_sf, clauses, week)
        return df
    except Exception as e:
        st.error(f"Error fetching final DMAs table: {e}")
        return pd.DataFrame()


def get_luminate_date(_sf):
    try:
        df = run_latest_dma_date_query(_sf)
        date = df['WEEK_ENDING_DATE'].max()
        return date
    except Exception as e:
        st.error(f'Error fetching latest Luminate week ending date: {e}')
        return pd.DataFrame()

# ----------------------------
# Streamlit App
# ----------------------------

def main():
    # Main section
    st.set_page_config(page_title="ATLANTIC TOP 500 DISTRIBUTOR DMA CHARTS", layout="wide")
    st.title("📈 ATLANTIC TOP 500 DISTRIBUTOR REGIONAL/DMA CHARTS")

    st.write(f'Reach out to {EMAIL} for any questions '
             'or suggestions regarding this tool 😊')
    st.write('🔑 Key:')
    st.write('📊 STS: Spotify Top Songs Chart ' \
    '📊 SP: Spotify Pulse Songs Chart ' \
    '📊 S: Shazam Top Songs Chart')

    sf = get_snowflake_connection()

    luminate_week_ending_date = get_luminate_date(sf)
    st.write(f"📅 DMA Week Ending: {luminate_week_ending_date.strftime('%B %d, %Y')}")
    st.write(f"📅 Spotify Week Ending: {luminate_week_ending_date.strftime('%B %d, %Y')}")
    st.write(f"📅 Shazam Date: {luminate_week_ending_date.strftime('%B %d, %Y')}")

    refresh = st.button("🔄 Refresh Data")

    if refresh:
        st.cache_data.clear()

    df = get_pivoted_data(sf, luminate_week_ending_date)
    distinct_dmas = [col[:-11] for col in df.columns if ' (STS Rank)' in col]

    # Search fields
    search_title = st.text_input('🔎 Search Title/Artist')
    selected_dmas = st.multiselect('🔎 Select DMAs', sorted(distinct_dmas))
    
    # hide_total_counts = st.checkbox('Hide Chart Total Counts')
    hide_sts = st.checkbox('Hide Spotify Top Songs')
    hide_sp = st.checkbox('Hide Spotify Pulse Songs')
    hide_s = st.checkbox('Hide Shazam Top Songs')

    charting_dmas_only = st.checkbox('Charting DMAs Only')
    charting_songs_only = st.checkbox('Charting Songs Only')

    if search_title:
        # Make search non-case-sensitive and able to search by
        # combinations of song and artist names
        search_words = search_title.lower().split()
        df = df[df.apply(
                lambda row: all(word in f"{row['ARTIST_NAME']} {row['ISRC_TITLE']}".lower() \
                                for word in search_words),
                axis=1
                )]
    
    if selected_dmas:
        dma_rank_cols = [col for col in df.columns if any(col.startswith(dma + ' (') \
                                                          for dma in selected_dmas)]
        df = df.drop([col for col in df.columns if col not in dma_rank_cols \
                      and ' (' in col], axis=1)

    # Display data on App
    def adjust_totals(df):
        # Drop columns to prevent duplicates
        for col in ['RANKING_SPOTIFY_TOP_SONGS_CHARTS',
                    'RANKING_SPOTIFY_PULSE_SONGS_CHARTS',
                    'RANKING_SHAZAM_CHARTS',
                    'TOTAL_DMA_APPEARANCES']:
            if col in df.columns:
                df.drop(columns=[col], inplace=True)
        
        sts_dmas = [col for col in df.columns if '(STS Rank)' in col]
        sp_dmas = [col for col in df.columns if '(SP Rank)' in col]
        s_dmas = [col for col in df.columns if '(S Rank)' in col]
        dmas = sts_dmas + sp_dmas + s_dmas

        df['RANKING_SPOTIFY_TOP_SONGS_CHARTS'] = df[sts_dmas].notna().sum(axis=1)
        df['RANKING_SPOTIFY_PULSE_SONGS_CHARTS'] = df[sp_dmas].notna().sum(axis=1)
        df['RANKING_SHAZAM_CHARTS'] = df[s_dmas].notna().sum(axis=1)
        df['TOTAL_DMA_APPEARANCES'] = df[dmas].notna().sum(axis=1)

        # Move chart count columns to the front
        base_cols = ['ISRC_TITLE', 'ARTIST_NAME']
        count_cols = ['TOTAL_DMA_APPEARANCES',
                    'RANKING_SPOTIFY_TOP_SONGS_CHARTS',
                    'RANKING_SPOTIFY_PULSE_SONGS_CHARTS',
                    'RANKING_SHAZAM_CHARTS']
        
        others = [col for col in df.columns if col not in base_cols + count_cols]
        df = df[base_cols + count_cols + others]
    
        return df
    
    df = adjust_totals(df)
    
    if hide_sts:
        if 'RANKING_SPOTIFY_TOP_SONGS_CHARTS' in df.columns:
            df = df.drop('RANKING_SPOTIFY_TOP_SONGS_CHARTS', axis=1)
        df = df.drop([col for col in df if '(STS Rank)' in col], axis=1)
    
    if hide_sp:
        if 'RANKING_SPOTIFY_PULSE_SONGS_CHARTS' in df.columns:
            df = df.drop('RANKING_SPOTIFY_PULSE_SONGS_CHARTS', axis=1)
        df = df.drop([col for col in df if '(SP Rank)' in col], axis=1)
    
    if hide_s:
        if 'RANKING_SHAZAM_CHARTS' in df.columns:
            df = df.drop('RANKING_SHAZAM_CHARTS', axis=1)
        df = df.drop([col for col in df if '(S Rank)' in col], axis=1)
    
    df = adjust_totals(df)
    
    if charting_dmas_only:
        df = df.dropna(axis=1,how='all')
    
    if charting_songs_only:
        if 'TOTAL_DMA_APPEARANCES' in df.columns:
            df = df[df['TOTAL_DMA_APPEARANCES'] > 0]
        else:
            st.warning('Cannot remove non-charting songs due to Hide Total Counts ' \
                       'being checked.')

    df = df.rename(columns={
        'ISRC_TITLE': 'TITLE',
        'ARTIST_NAME': 'ARTIST',
        'TOTAL_DMA_APPEARANCES': 'TOTAL CHART APPEARANCES',
        'RANKING_SPOTIFY_TOP_SONGS_CHARTS': 'TOTAL CHARTING SPOTIFY TOP SONGS COUNT',
        'RANKING_SPOTIFY_PULSE_SONGS_CHARTS': 'TOTAL CHARTING SPOTIFY PULSE COUNT',
        'RANKING_SHAZAM_CHARTS': 'TOTAL CHARTING SHAZAM COUNT'
    })


    if 'TOTAL CHART APPEARANCES' in df:
        df = df.sort_values('TOTAL CHART APPEARANCES', ascending=False)

    # Download data as CSV
    st.download_button('📥 Download CSV', df.to_csv(index=False), 'dma_charts.csv', 'text/csv')

    # Show final data
    st.dataframe(df, hide_index=True)

# ----------------------------
# Run the App
# ----------------------------
 
if __name__ == "__main__":
    main()
