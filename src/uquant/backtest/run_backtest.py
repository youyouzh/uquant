"""
回测执行模块
使用 Backtrader 进行策略回测
"""
import backtrader as bt
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
from loguru import logger
from pathlib import Path
import sys

# 添加父目录到路径以便导入
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import settings
from utils.data_fetcher import DataFetcher
from strategies.etf_strategy import MACrossStrategy, DualThrustStrategy


class BacktestRunner:
    """回测执行器"""
    
    def __init__(self, strategy_class, **strategy_params):
        """
        初始化回测执行器
        
        Parameters
        ----------
        strategy_class : class
            策略类
        strategy_params : dict
            策略参数
        """
        self.strategy_class = strategy_class
        self.strategy_params = strategy_params
        self.cerebro = None
        self.results = None
        self.stats = None
    
    def setup_cerebro(
        self,
        cash=1000000,
        commission=0.0003,
        slippage=0.001,
        stake=100,
        name="backtest"
    ):
        """
        配置 Cerebro 引擎
        
        Parameters
        ----------
        cash : float
            初始资金
        commission : float
            手续费率
        slippage : float
            滑点
        stake : int
            每笔交易数量（如果策略中未指定）
        name : str
            回测名称
        """
        self.cerebro = bt.Cerebro()
        
        # 设置初始资金
        self.cerebro.broker.setcash(cash)
        
        # 设置手续费
        self.cerebro.broker.setcommission(commission=commission)
        
        # 设置滑点
        self.cerebro.broker.set_slippage(
            slip_open=slippage,
            slip_limit=True,
            slip_match=True,
            slip_out=False
        )
        
        # 添加分析器
        self.cerebro.addanalyzer(bt.analyzers.TimeReturn, _name='time_return')
        self.cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe', 
                                riskfreerate=0.02, annualize=True)
        self.cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
        self.cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trade')
        self.cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
        
        logger.info(f"Cerebo 配置完成 - 初始资金：{cash}, 手续费率：{commission}")
    
    def add_data(
        self,
        df: pd.DataFrame,
        fromdate=None,
        todate=None,
        name="data"
    ):
        """
        添加数据源
        
        Parameters
        ----------
        df : pd.DataFrame
            OHLCV 数据
        fromdate : datetime
            开始日期
        todate : datetime
            结束日期
        name : str
            数据名称
        """
        dataframe = bt.feeds.PandasData(
            dataname=df,
            datetime=None,  # 使用 DataFrame 的 index
            open='open',
            high='high',
            low='low',
            close='close',
            volume='volume',
            openinterest=-1,
            fromdate=fromdate,
            todate=todate
        )
        
        self.cerebro.adddata(dataframe, name=name)
        logger.info(f"已添加数据源：{name}, {len(df)} 条记录")
    
    def run(self) -> list:
        """
        运行回测
        
        Returns
        -------
        list
            回测结果
        """
        if not self.cerebro:
            raise ValueError("请先调用 setup_cerebro() 配置引擎")
        
        # 添加策略
        self.cerebro.addstrategy(self.strategy_class, **self.strategy_params)
        
        logger.info("开始运行回测...")
        self.results = self.cerebro.run()
        logger.info("回测完成")
        
        return self.results
    
    def get_stats(self) -> dict:
        """
        获取回测统计信息
        
        Returns
        -------
        dict
            统计信息字典
        """
        if not self.results:
            raise ValueError("请先运行回测")
        
        strat = self.results[0]
        
        stats = {
            'initial_cash': self.cerebro.broker.startingcash,
            'final_value': self.cerebro.broker.getvalue(),
            'total_return': (self.cerebro.broker.getvalue() - 
                           self.cerebro.broker.startingcash),
            'return_pct': ((self.cerebro.broker.getvalue() / 
                          self.cerebro.broker.startingcash - 1) * 100),
        }
        
        # 夏普比率
        sharpe = strat.analyzers.sharpe.get_analysis()
        stats['sharpe_ratio'] = sharpe.get('sharperatio', None)
        
        # 最大回撤
        drawdown = strat.analyzers.drawdown.get_analysis()
        stats['max_drawdown'] = drawdown.max.drawdown
        stats['max_drawdown_len'] = drawdown.max.len
        
        # 交易分析
        trade_analyzer = strat.analyzers.trade.get_analysis()
        if hasattr(trade_analyzer, 'total') and hasattr(trade_analyzer.total, 'total'):
            stats['total_trades'] = trade_analyzer.total.total
        if hasattr(trade_analyzer, 'won') and hasattr(trade_analyzer.won, 'total'):
            stats['won_trades'] = trade_analyzer.won.total
        if hasattr(trade_analyzer, 'lost') and hasattr(trade_analyzer.lost, 'total'):
            stats['lost_trades'] = trade_analyzer.lost.total
        
        # 年化收益率
        time_return = strat.analyzers.time_return.get_analysis()
        if time_return:
            returns = list(time_return.values())
            if returns:
                stats['annual_return'] = sum(returns) / len(returns) * 252 * 100
        
        self.stats = stats
        return stats
    
    def print_stats(self):
        """打印统计信息"""
        if not self.stats:
            self.get_stats()
        
        logger.info("=" * 60)
        logger.info("回测结果统计")
        logger.info("=" * 60)
        logger.info(f"初始资金：{self.stats['initial_cash']:,.2f}")
        logger.info(f"最终市值：{self.stats['final_value']:,.2f}")
        logger.info(f"总收益：{self.stats['total_return']:,.2f}")
        logger.info(f"收益率：{self.stats['return_pct']:.2f}%")
        if self.stats.get('annual_return'):
            logger.info(f"年化收益：{self.stats['annual_return']:.2f}%")
        if self.stats.get('sharpe_ratio'):
            logger.info(f"夏普比率：{self.stats['sharpe_ratio']:.2f}")
        logger.info(f"最大回撤：{self.stats['max_drawdown']:.2f}%")
        if self.stats.get('total_trades'):
            logger.info(f"总交易次数：{self.stats['total_trades']}")
        if self.stats.get('won_trades'):
            logger.info(f"盈利交易：{self.stats['won_trades']}")
        if self.stats.get('lost_trades'):
            logger.info(f"亏损交易：{self.stats['lost_trades']}")
        logger.info("=" * 60)
    
    def plot(self, filename=None, show=True):
        """
        绘制回测结果
        
        Parameters
        ----------
        filename : str
            保存文件名
        show : bool
            是否显示图表
        """
        if not self.results:
            raise ValueError("请先运行回测")
        
        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
        plt.rcParams['axes.unicode_minus'] = False
        
        fig = self.cerebro.plot(style='candlestick', 
                               figsize=(16, 9),
                               volume=True)
        
        if filename:
            save_path = Path(settings.BASE_DIR) / "results" / filename
            save_path.parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"图表已保存到：{save_path}")
        
        if show:
            plt.show()
        
        plt.close()


def run_single_backtest(
    symbol: str,
    strategy_class=MACrossStrategy,
    start_date: str = None,
    end_date: str = None,
    cash: float = 1000000,
    **strategy_params
):
    """
    运行单个 ETF 的回测
    
    Parameters
    ----------
    symbol : str
        ETF 代码
    strategy_class : class
        策略类
    start_date : str
        开始日期 YYYY-MM-DD
    end_date : str
        结束日期 YYYY-MM-DD
    cash : float
        初始资金
    strategy_params : dict
        策略参数
        
    Returns
    -------
    dict
        回测统计信息
    """
    logger.info(f"\n{'='*60}")
    logger.info(f"开始回测 {symbol}")
    logger.info(f"{'='*60}")
    
    # 获取数据
    fetcher = DataFetcher()
    df = fetcher.fetch_etf_daily_data(symbol, start_date, end_date)
    
    # 创建回测执行器
    runner = BacktestRunner(strategy_class, **strategy_params)
    
    # 配置 cerebro
    runner.setup_cerebro(cash=cash)
    
    # 添加数据
    runner.add_data(df, name=symbol)
    
    # 运行回测
    runner.run()
    
    # 获取并打印统计信息
    stats = runner.get_stats()
    runner.print_stats()
    
    # 绘图
    plot_filename = f"{symbol.replace('.', '_')}_backtest.png"
    runner.plot(filename=plot_filename, show=False)
    
    return stats


def run_multi_backtest(
    etf_list: list,
    strategy_class=MACrossStrategy,
    start_date: str = None,
    end_date: str = None,
    cash: float = 1000000,
    **strategy_params
):
    """
    批量运行多个 ETF 的回测
    
    Parameters
    ----------
    etf_list : list
        ETF 列表
    strategy_class : class
        策略类
    start_date : str
        开始日期
    end_date : str
        结束日期
    cash : float
        初始资金
    strategy_params : dict
        策略参数
        
    Returns
    -------
    dict
        {symbol: stats} 格式的字典，包含每个 ETF 的统计信息
    """
    all_results = {}
    
    for symbol in etf_list:
        try:
            stats = run_single_backtest(
                symbol=symbol,
                strategy_class=strategy_class,
                start_date=start_date,
                end_date=end_date,
                cash=cash,
                **strategy_params
            )
            all_results[symbol] = stats
        except Exception as e:
            logger.error(f"{symbol} 回测失败：{str(e)}")
            continue
    
    # 汇总结果
    logger.info("\n" + "="*60)
    logger.info("回测结果汇总")
    logger.info("="*60)
    
    for symbol, stats in all_results.items():
        logger.info(f"{symbol}: 收益率={stats['return_pct']:.2f}%, "
                   f"夏普={stats.get('sharpe_ratio', 'N/A')}")
    
    return all_results


if __name__ == "__main__":
    # 示例：运行均线策略回测
    result = run_single_backtest(
        symbol="510300.SH",
        strategy_class=MACrossStrategy,
        fast_period=10,
        slow_period=30,
        cash=100000,
        start_date="20220101",
        end_date="20241231"
    )
