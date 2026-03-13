"""
技术指标计算模块
提供常用的技术分析指标
"""
import pandas as pd
import numpy as np
from loguru import logger


class TechnicalIndicators:
    """技术指标计算类"""
    
    @staticmethod
    def calculate_ma(df: pd.DataFrame, periods: list = [5, 10, 20, 60]) -> pd.DataFrame:
        """
        计算移动平均线（MA）
        
        Parameters
        ----------
        df : pd.DataFrame
            包含 close 列的 DataFrame
        periods : list
            周期列表，默认 [5, 10, 20, 60]
            
        Returns
        -------
        pd.DataFrame
            添加了 MA 列的 DataFrame
        """
        df_copy = df.copy()
        
        for period in periods:
            col_name = f'ma{period}'
            df_copy[col_name] = df_copy['close'].rolling(window=period).mean()
            logger.debug(f"已计算 {col_name}")
        
        return df_copy
    
    @staticmethod
    def calculate_ema(df: pd.DataFrame, periods: list = [12, 26]) -> pd.DataFrame:
        """
        计算指数移动平均线（EMA）
        
        Parameters
        ----------
        df : pd.DataFrame
            包含 close 列的 DataFrame
        periods : list
            周期列表，默认 [12, 26]
            
        Returns
        -------
        pd.DataFrame
            添加了 EMA 列的 DataFrame
        """
        df_copy = df.copy()
        
        for period in periods:
            col_name = f'ema{period}'
            df_copy[col_name] = df_copy['close'].ewm(span=period, adjust=False).mean()
            logger.debug(f"已计算 {col_name}")
        
        return df_copy
    
    @staticmethod
    def calculate_macd(df: pd.DataFrame, fast=12, slow=26, signal=9) -> pd.DataFrame:
        """
        计算 MACD 指标
        
        Parameters
        ----------
        df : pd.DataFrame
            包含 close 列的 DataFrame
        fast : int
            快速 EMA 周期，默认 12
        slow : int
            慢速 EMA 周期，默认 26
        signal : int
            信号线周期，默认 9
            
        Returns
        -------
        pd.DataFrame
            添加了 DIF、DEA、MACD 列的 DataFrame
        """
        df_copy = df.copy()
        
        # 计算快慢 EMA
        ema_fast = df_copy['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = df_copy['close'].ewm(span=slow, adjust=False).mean()
        
        # DIF = 快 EMA - 慢 EMA
        df_copy['dif'] = ema_fast - ema_slow
        
        # DEA = DIF 的 EMA
        df_copy['dea'] = df_copy['dif'].ewm(span=signal, adjust=False).mean()
        
        # MACD 柱 = 2 * (DIF - DEA)
        df_copy['macd'] = 2 * (df_copy['dif'] - df_copy['dea'])
        
        logger.debug("已计算 MACD 指标")
        return df_copy
    
    @staticmethod
    def calculate_rsi(df: pd.DataFrame, periods: list = [6, 12, 24]) -> pd.DataFrame:
        """
        计算 RSI（相对强弱指标）
        
        Parameters
        ----------
        df : pd.DataFrame
            包含 close 列的 DataFrame
        periods : list
            周期列表，默认 [6, 12, 24]
            
        Returns
        -------
        pd.DataFrame
            添加了 RSI 列的 DataFrame
        """
        df_copy = df.copy()
        
        for period in periods:
            delta = df_copy['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            
            col_name = f'rsi{period}'
            df_copy[col_name] = rsi
            logger.debug(f"已计算 {col_name}")
        
        return df_copy
    
    @staticmethod
    def calculate_kdj(df: pd.DataFrame, n=9, m1=3, m2=3) -> pd.DataFrame:
        """
        计算 KDJ 指标
        
        Parameters
        ----------
        df : pd.DataFrame
            包含 high、low、close 列的 DataFrame
        n : int
            RSV 计算周期，默认 9
        m1 : int
            K 值周期，默认 3
        m2 : int
            D 值周期，默认 3
            
        Returns
        -------
        pd.DataFrame
            添加了 K、D、J 列的 DataFrame
        """
        df_copy = df.copy()
        
        # 计算 RSV
        low_n = df_copy['low'].rolling(window=n).min()
        high_n = df_copy['high'].rolling(window=n).max()
        rsv = (df_copy['close'] - low_n) / (high_n - low_n) * 100
        
        # 计算 K 值
        df_copy['k'] = rsv.ewm(com=m1-1, min_periods=m1).mean()
        
        # 计算 D 值
        df_copy['d'] = df_copy['k'].ewm(com=m2-1, min_periods=m2).mean()
        
        # 计算 J 值
        df_copy['j'] = 3 * df_copy['k'] - 2 * df_copy['d']
        
        logger.debug("已计算 KDJ 指标")
        return df_copy
    
    @staticmethod
    def calculate_bollinger(df: pd.DataFrame, period=20, std_dev=2) -> pd.DataFrame:
        """
        计算布林带（Bollinger Bands）
        
        Parameters
        ----------
        df : pd.DataFrame
            包含 close 列的 DataFrame
        period : int
            中轨周期，默认 20
        std_dev : float
            标准差倍数，默认 2
            
        Returns
        -------
        pd.DataFrame
            添加了 upper、middle、lower 列的 DataFrame
        """
        df_copy = df.copy()
        
        # 中轨
        df_copy['middle'] = df_copy['close'].rolling(window=period).mean()
        
        # 标准差
        rolling_std = df_copy['close'].rolling(window=period).std()
        
        # 上轨和下轨
        df_copy['upper'] = df_copy['middle'] + (rolling_std * std_dev)
        df_copy['lower'] = df_copy['middle'] - (rolling_std * std_dev)
        
        logger.debug("已计算 Bollinger Bands")
        return df_copy
    
    @staticmethod
    def calculate_volatility(df: pd.DataFrame, period=20) -> pd.DataFrame:
        """
        计算波动率（年化）
        
        Parameters
        ----------
        df : pd.DataFrame
            包含 close 列的 DataFrame
        period : int
            计算周期，默认 20
            
        Returns
        -------
        pd.DataFrame
            添加了 volatility 列的 DataFrame
        """
        df_copy = df.copy()
        
        # 计算日收益率
        returns = df_copy['close'].pct_change()
        
        # 滚动标准差（年化）
        df_copy['volatility'] = returns.rolling(window=period).std() * np.sqrt(252)
        
        logger.debug("已计算波动率")
        return df_copy
    
    @staticmethod
    def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
        """
        添加所有技术指标
        
        Parameters
        ----------
        df : pd.DataFrame
            包含 OHLC 数据的 DataFrame
            
        Returns
        -------
        pd.DataFrame
            添加了所有技术指标的 DataFrame
        """
        df_result = df.copy()
        
        # 均线
        df_result = TechnicalIndicators.calculate_ma(df_result)
        
        # EMA
        df_result = TechnicalIndicators.calculate_ema(df_result)
        
        # MACD
        df_result = TechnicalIndicators.calculate_macd(df_result)
        
        # RSI
        df_result = TechnicalIndicators.calculate_rsi(df_result)
        
        # KDJ
        df_result = TechnicalIndicators.calculate_kdj(df_result)
        
        # 布林带
        df_result = TechnicalIndicators.calculate_bollinger(df_result)
        
        # 波动率
        df_result = TechnicalIndicators.calculate_volatility(df_result)
        
        logger.info("已计算所有技术指标")
        return df_result
