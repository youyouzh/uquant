"""
ETF 策略模块
包含多种 ETF 交易策略的 Backtrader 实现
"""
import backtrader as bt
from loguru import logger


class ETFStrategy(bt.Strategy):
    """ETF 策略基类"""
    
    params = (
        ('name', 'ETF Strategy'),
    )
    
    def __init__(self):
        self.dataclose = self.datas[0].close
        self.order = None
        self.buyprice = None
        self.buycomm = None
        
    def notify_order(self, order):
        """订单状态通知"""
        if order.status in [order.Submitted, order.Accepted]:
            return
        
        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(f'买入执行，价格：{order.executed.price:.2f}, '
                        f'成本：{order.executed.value:.2f}, '
                        f'手续费：{order.executed.comm:.2f}')
                self.buyprice = order.executed.price
                self.buycomm = order.executed.comm
            else:
                self.log(f'卖出执行，价格：{order.executed.price:.2f}, '
                        f'成本：{order.executed.value:.2f}, '
                        f'手续费：{order.executed.comm:.2f}')
            
            self.bar_executed = len(self)
        
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log('订单取消/保证金不足/拒绝')
        
        self.order = None
    
    def notify_trade(self, trade):
        """交易完成通知"""
        if not trade.isclosed:
            return
        
        self.log(f'交易利润 - 毛利润：{trade.pnl:.2f}, 净利润：{trade.pnlcomm:.2f}')
    
    def log(self, txt, dt=None):
        """日志记录"""
        dt = dt or self.datas[0].datetime.date(0)
        logger.debug(f'{dt.isoformat()} | {self.p.name} | {txt}')
    
    def get_position_size(self, target_percent=0.95):
        """
        计算目标仓位大小
        
        Parameters
        ----------
        target_percent : float
            目标仓位比例，默认 95%（保留 5% 现金）
            
        Returns
        -------
        int
            购买数量
        """
        available_cash = self.broker.getcash() * target_percent
        current_price = self.dataclose[0]
        size = int(available_cash / current_price)
        return size


class MACrossStrategy(ETFStrategy):
    """
    均线交叉策略
    
    当短期均线上穿长期均线时买入
    当短期均线下穿长期均线时卖出
    """
    
    params = (
        ('fast_period', 10),      # 快速均线周期
        ('slow_period', 30),      # 慢速均线周期
        ('name', 'MA Cross'),
    )
    
    def __init__(self):
        super().__init__()
        
        # 计算两条均线
        self.fast_ma = bt.indicators.SMA(
            self.dataclose, period=self.p.fast_period
        )
        self.slow_ma = bt.indicators.SMA(
            self.dataclose, period=self.p.slow_period
        )
        
        # 金叉信号：快线上穿慢线
        self.crossover = bt.indicators.CrossOver(self.fast_ma, self.slow_ma)
    
    def next(self):
        """每个 bar 调用一次"""
        if self.order:
            return
        
        if not self.position:
            # 空仓时，如果出现金叉，买入
            if self.crossover > 0:
                self.log(f'买入信号 - 收盘价：{self.dataclose[0]:.2f}')
                size = self.get_position_size()
                self.order = self.buy(size=size)
        else:
            # 持仓时，如果出现死叉，卖出
            if self.crossover < 0:
                self.log(f'卖出信号 - 收盘价：{self.dataclose[0]:.2f}')
                self.order = self.sell(size=self.position.size)


class DualThrustStrategy(ETFStrategy):
    """
    Dual Thrust 策略（双阈值突破策略）
    
    基于前 N 日的最高价、最低价和收盘价计算上下轨
    价格突破上轨时买入，跌破下轨时卖出
    """
    
    params = (
        ('lookback_period', 4),   # 回看周期
        ('k1', 0.6),              # 上轨系数
        ('k2', 0.6),              # 下轨系数
        ('name', 'Dual Thrust'),
    )
    
    def __init__(self):
        super().__init__()
        
        # 计算过去 N 天的最高价和最低价
        self.highest_high = bt.indicators.Highest(
            self.data.high(-1), period=self.p.lookback_period
        )
        self.lowest_low = bt.indicators.Lowest(
            self.data.low(-1), period=self.p.lookback_period
        )
        self.prev_close = self.data.close(-1)
        
        # 计算 Range
        self.range_val = bt.Max(
            self.highest_high - self.prev_close,
            self.prev_close - self.lowest_low
        )
        
        # 上下轨
        self.upper_bound = self.prev_close + self.p.k1 * self.range_val
        self.lower_bound = self.prev_close - self.p.k2 * self.range_val
    
    def next(self):
        """每个 bar 调用一次"""
        if self.order:
            return
        
        current_price = self.dataclose[0]
        
        if not self.position:
            # 空仓时，价格突破上轨，买入
            if current_price > self.upper_bound[0]:
                self.log(f'突破上轨买入 - 价格：{current_price:.2f}, '
                        f'上轨：{self.upper_bound[0]:.2f}')
                size = self.get_position_size()
                self.order = self.buy(size=size)
        else:
            # 持仓时，价格跌破下轨，卖出
            if current_price < self.lower_bound[0]:
                self.log(f'跌破下轨卖出 - 价格：{current_price:.2f}, '
                        f'下轨：{self.lower_bound[0]:.2f}')
                self.order = self.sell(size=self.position.size)


class RSIStrategy(ETFStrategy):
    """
    RSI 超买超卖策略
    
    RSI 低于超卖线时买入
    RSI 高于超买线时卖出
    """
    
    params = (
        ('rsi_period', 14),       # RSI 周期
        ('oversold', 30),         # 超卖线
        ('overbought', 70),       # 超买线
        ('name', 'RSI Strategy'),
    )
    
    def __init__(self):
        super().__init__()
        
        # 计算 RSI
        self.rsi = bt.indicators.RSI(
            self.dataclose, period=self.p.rsi_period
        )
    
    def next(self):
        """每个 bar 调用一次"""
        if self.order:
            return
        
        current_rsi = self.rsi[0]
        
        if not self.position:
            # 空仓时，RSI 超卖，买入
            if current_rsi < self.p.oversold:
                self.log(f'RSI 超卖买入 - RSI: {current_rsi:.2f}')
                size = self.get_position_size()
                self.order = self.buy(size=size)
        else:
            # 持仓时，RSI 超买，卖出
            if current_rsi > self.p.overbought:
                self.log(f'RSI 超买卖出 - RSI: {current_rsi:.2f}')
                self.order = self.sell(size=self.position.size)
