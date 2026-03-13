"""
信号生成模块
每日计算 ETF 交易信号
"""
import pandas as pd
from datetime import datetime, timedelta
from loguru import logger
from pathlib import Path
import json
import sys

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import settings
from utils.data_fetcher import DataFetcher
from utils.indicators import TechnicalIndicators


class SignalGenerator:
    """信号生成器"""
    
    def __init__(self):
        self.data_fetcher = DataFetcher()
        self.signal_history = []
    
    def generate_ma_signal(self, df: pd.DataFrame, symbol: str) -> dict:
        """
        生成均线策略信号
        
        Parameters
        ----------
        df : pd.DataFrame
            OHLCV 数据
        symbol : str
            ETF 代码
            
        Returns
        -------
        dict
            信号信息
        """
        # 计算均线
        df_with_indicators = TechnicalIndicators.calculate_ma(df, periods=[10, 30])
        
        # 获取最新数据
        latest_date = df_with_indicators.index[-1]
        latest_close = df_with_indicators['close'].iloc[-1]
        ma10 = df_with_indicators['ma10'].iloc[-1]
        ma30 = df_with_indicators['ma30'].iloc[-1]
        
        # 判断信号
        signal = "HOLD"
        if ma10 > ma30:
            signal = "BUY"
        elif ma10 < ma30:
            signal = "SELL"
        
        signal_info = {
            'symbol': symbol,
            'date': latest_date,
            'signal': signal,
            'price': latest_close,
            'ma10': ma10,
            'ma30': ma30,
            'strategy': 'MA_CROSS',
            'reason': f"MA10({ma10:.2f}) {'>' if signal=='BUY' else '<' if signal=='SELL' else '='} MA30({ma30:.2f})"
        }
        
        logger.info(f"{symbol} 均线信号：{signal} - {signal_info['reason']}")
        return signal_info
    
    def generate_macd_signal(self, df: pd.DataFrame, symbol: str) -> dict:
        """
        生成 MACD 策略信号
        
        Parameters
        ----------
        df : pd.DataFrame
            OHLCV 数据
        symbol : str
            ETF 代码
            
        Returns
        -------
        dict
            信号信息
        """
        # 计算 MACD
        df_with_indicators = TechnicalIndicators.calculate_macd(df)
        
        # 获取最新数据
        latest_date = df_with_indicators.index[-1]
        latest_close = df_with_indicators['close'].iloc[-1]
        dif = df_with_indicators['dif'].iloc[-1]
        dea = df_with_indicators['dea'].iloc[-1]
        macd = df_with_indicators['macd'].iloc[-1]
        
        # 判断信号
        signal = "HOLD"
        if dif > dea and macd > 0:
            signal = "BUY"
        elif dif < dea and macd < 0:
            signal = "SELL"
        
        signal_info = {
            'symbol': symbol,
            'date': latest_date,
            'signal': signal,
            'price': latest_close,
            'dif': dif,
            'dea': dea,
            'macd': macd,
            'strategy': 'MACD',
            'reason': f"DIF({dif:.4f}) {'>' if signal=='BUY' else '<' if signal=='SELL' else '='} DEA({dea:.4f}), MACD={macd:.4f}"
        }
        
        logger.info(f"{symbol} MACD 信号：{signal} - {signal_info['reason']}")
        return signal_info
    
    def generate_rsi_signal(self, df: pd.DataFrame, symbol: str) -> dict:
        """
        生成 RSI 策略信号
        
        Parameters
        ----------
        df : pd.DataFrame
            OHLCV 数据
        symbol : str
            ETF 代码
            
        Returns
        -------
        dict
            信号信息
        """
        # 计算 RSI
        df_with_indicators = TechnicalIndicators.calculate_rsi(df, periods=[14])
        
        # 获取最新数据
        latest_date = df_with_indicators.index[-1]
        latest_close = df_with_indicators['close'].iloc[-1]
        rsi = df_with_indicators['rsi14'].iloc[-1]
        
        # 判断信号
        signal = "HOLD"
        oversold = 30
        overbought = 70
        
        if rsi < oversold:
            signal = "BUY"
        elif rsi > overbought:
            signal = "SELL"
        
        signal_info = {
            'symbol': symbol,
            'date': latest_date,
            'signal': signal,
            'price': latest_close,
            'rsi': rsi,
            'strategy': 'RSI',
            'reason': f"RSI({rsi:.2f}) {'<' if signal=='BUY' else '>' if signal=='SELL' else '在'} 超卖/超买区"
        }
        
        logger.info(f"{symbol} RSI 信号：{signal} - {signal_info['reason']}")
        return signal_info
    
    def generate_all_signals(self, etf_list: list = None) -> list:
        """
        批量生成所有 ETF 的信号
        
        Parameters
        ----------
        etf_list : list
            ETF 列表，默认为配置中的 ETF_POOL
            
        Returns
        -------
        list
            所有信号列表
        """
        etf_list = etf_list or settings.get_etf_list()
        all_signals = []
        
        for symbol in etf_list:
            try:
                # 获取数据
                df = self.data_fetcher.fetch_etf_daily_data(symbol)
                
                # 生成各种策略的信号
                signals = [
                    self.generate_ma_signal(df, symbol),
                    self.generate_macd_signal(df, symbol),
                    self.generate_rsi_signal(df, symbol)
                ]
                
                all_signals.extend(signals)
                
            except Exception as e:
                logger.error(f"生成 {symbol} 信号失败：{str(e)}")
                continue
        
        self.signal_history = all_signals
        logger.info(f"成功生成 {len(all_signals)} 条信号")
        return all_signals
    
    def save_signals(self, signals: list = None, filename: str = None):
        """
        保存信号到文件
        
        Parameters
        ----------
        signals : list
            信号列表
        filename : str
            文件名
        """
        signals = signals or self.signal_history
        filename = filename or f"signals_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        save_path = settings.BASE_DIR / "signals" / "output" / filename
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 序列化（处理 datetime 对象）
        serializable_signals = []
        for signal in signals:
            s = signal.copy()
            if isinstance(s.get('date'), datetime):
                s['date'] = s['date'].isoformat()
            serializable_signals.append(s)
        
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(serializable_signals, f, ensure_ascii=False, indent=2)
        
        logger.info(f"信号已保存到：{save_path}")
        return save_path


class SignalManager:
    """信号管理器"""
    
    def __init__(self):
        self.generator = SignalGenerator()
        self.current_signals = []
    
    def get_latest_signals(self, strategy: str = None) -> list:
        """
        获取最新信号
        
        Parameters
        ----------
        strategy : str
            策略类型，如 'MA_CROSS', 'MACD', 'RSI'
            
        Returns
        -------
        list
            信号列表
        """
        if strategy:
            return [s for s in self.current_signals if s['strategy'] == strategy]
        return self.current_signals
    
    def get_buy_signals(self, strategy: str = None) -> list:
        """获取买入信号"""
        signals = self.get_latest_signals(strategy)
        return [s for s in signals if s['signal'] == 'BUY']
    
    def get_sell_signals(self, strategy: str = None) -> list:
        """获取卖出信号"""
        signals = self.get_latest_signals(strategy)
        return [s for s in signals if s['signal'] == 'SELL']
    
    def update_signals(self):
        """更新信号"""
        self.current_signals = self.generator.generate_all_signals()
        return self.current_signals
    
    def export_to_excel(self, filename: str = None):
        """导出信号到 Excel"""
        import pandas as pd
        
        signals = self.current_signals
        if not signals:
            logger.warning("没有信号可导出")
            return
        
        df = pd.DataFrame(signals)
        
        filename = filename or f"ETF_Signals_{datetime.now().strftime('%Y%m%d')}.xlsx"
        save_path = settings.BASE_DIR / "signals" / "output" / filename
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        df.to_excel(save_path, index=False)
        logger.info(f"信号已导出到：{save_path}")
        return save_path


if __name__ == "__main__":
    # 示例：生成并保存信号
    manager = SignalManager()
    signals = manager.update_signals()
    
    # 打印买入信号
    buy_signals = manager.get_buy_signals()
    logger.info("\n=== 买入信号 ===")
    for s in buy_signals:
        logger.info(f"{s['symbol']}: {s['strategy']} - {s['reason']}")
    
    # 保存信号
    manager.generator.save_signals()
    
    # 导出 Excel
    manager.export_to_excel()
