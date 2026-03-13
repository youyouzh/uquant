"""
数据获取模块
使用 akshare 从各类数据源获取 ETF 数据
"""
import akshare as ak
import pandas as pd
from datetime import datetime
from loguru import logger
from ..config.settings import settings


class DataFetcher:
    """ETF 数据获取类"""
    
    def __init__(self):
        self.logger = logger
        
    def fetch_etf_daily_data(
        self,
        symbol: str,
        start_date: str = None,
        end_date: str = None,
        adjust: str = "qfq"
    ) -> pd.DataFrame:
        """
        获取 ETF 日线数据
        
        Parameters
        ----------
        symbol : str
            ETF 代码，如 '510300.SH'
        start_date : str
            开始日期，格式 YYYYMMDD
        end_date : str
            结束日期，格式 YYYYMMDD
        adjust : str
            复权类型：'qfq'-前复权，'hfq'-后复权，''-不复权
            
        Returns
        -------
        pd.DataFrame
            包含开盘价、最高价、最低价、收盘价、成交量等列的 DataFrame
        """
        start_date = start_date or settings.AKSHARE_START_DATE
        end_date = end_date or settings.AKSHARE_END_DATE
        
        try:
            # 移除后缀，akshare 只需要数字部分
            symbol_code = symbol.split('.')[0]
            
            self.logger.info(f"正在获取 {symbol} 的数据，时间范围：{start_date} - {end_date}")
            
            # 使用 akshare 获取 ETF 日线数据
            df = ak.fund_etf_hist_em(
                symbol=symbol_code,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust=adjust
            )
            
            # 重命名列名为英文
            column_mapping = {
                "日期": "date",
                "开盘": "open",
                "收盘": "close",
                "最高": "high",
                "最低": "low",
                "成交量": "volume",
                "成交额": "amount",
                "振幅": "amplitude",
                "涨跌幅": "pct_change",
                "涨跌额": "change",
                "换手率": "turnover"
            }
            
            df = df.rename(columns=column_mapping)
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date')
            
            # 添加 symbol 列
            df['symbol'] = symbol
            
            self.logger.success(f"成功获取 {symbol} 的数据，共 {len(df)} 条记录")
            
            return df
            
        except Exception as e:
            self.logger.error(f"获取 {symbol} 数据失败：{str(e)}")
            raise
    
    def fetch_all_etf_data(
        self,
        etf_list: list = None,
        save_to_csv: bool = True
    ) -> dict:
        """
        批量获取所有 ETF 数据
        
        Parameters
        ----------
        etf_list : list
            ETF 列表，默认为配置中的 ETF_POOL
        save_to_csv : bool
            是否保存到 CSV 文件
            
        Returns
        -------
        dict
            {symbol: DataFrame} 格式的字典
        """
        etf_list = etf_list or settings.get_etf_list()
        data_dict = {}
        
        for symbol in etf_list:
            try:
                df = self.fetch_etf_daily_data(symbol)
                data_dict[symbol] = df
                
                # 保存到 CSV
                if save_to_csv:
                    csv_path = settings.RAW_DATA_DIR / f"{symbol.replace('.', '_')}.csv"
                    df.to_csv(csv_path)
                    self.logger.info(f"数据已保存到：{csv_path}")
                    
            except Exception as e:
                self.logger.error(f"获取 {symbol} 数据失败，跳过。错误：{str(e)}")
                continue
        
        self.logger.info(f"成功获取 {len(data_dict)} 只 ETF 的数据")
        return data_dict
    
    def save_to_csv(self, df: pd.DataFrame, symbol: str):
        """保存数据到 CSV 文件"""
        csv_path = settings.RAW_DATA_DIR / f"{symbol.replace('.', '_')}.csv"
        df.to_csv(csv_path)
        self.logger.info(f"数据已保存到：{csv_path}")
    
    def load_from_csv(self, symbol: str) -> pd.DataFrame:
        """从 CSV 文件加载数据"""
        csv_path = settings.RAW_DATA_DIR / f"{symbol.replace('.', '_')}.csv"
        if not csv_path.exists():
            raise FileNotFoundError(f"文件不存在：{csv_path}")
        
        df = pd.read_csv(csv_path, index_col='date', parse_dates=True)
        self.logger.info(f"从 {csv_path} 加载了 {len(df)} 条记录")
        return df
