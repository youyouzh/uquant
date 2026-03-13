# ETF 量化研究模块

基于 Python 的 ETF 量化交易研究框架，支持数据获取、策略回测、信号生成等功能。

## 🚀 快速开始

### 安装uv环境管理器（如果已经安装可跳过）

uv一个用 Rust 编写的极快 Python 包和项目管理工具，基本大部分项目都使用该工具进行python包依赖管理。

如果本地已经有uv和python环境，可以跳过该步骤。下面命令下载并按照uv最新版。

- windows通过`powershell`运行命令下面命令安装：`powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
- macOS/Linux通过`curl`或者`wget`下载安装：`curl -LsSf https://astral.sh/uv/install.sh | sh`或者`wget -qO- https://astral.sh/uv/install.sh | sh`
- 若需要制定特殊版本安装，将下载的url修改即可，比如安装0.5版本可使用`curl -LsSf https://astral.sh/uv/0.5.5/install.sh | sh`
- 如果已经安装python可以使用pip进行安装：`pip install uv`
- 如果需要从系统中移除 `uv`，只需删除 `uv` 和 `uvx` 二进制文件
  - `uv cache clean`
  - `rm -r "$(uv python dir)"`
  - `rm -r "$(uv tool dir)"`
- 最后通过`uv --version`命令检查是否安装成功
- 常用uv命令
  - 安装依赖: `uv sync`
  - 添加新依赖: `uv add package_name`
  - 添加开发依赖: `uv add --dev package_name`
  - 添加分组依赖: `uv add --group channel package_name`
  - 更新依赖: `uv sync --upgrade`
  - 清理缓存: `uv cache clean`

### 安装Python和项目依赖

#### 使用uv创建虚拟环境（推荐）

```shell
# 可选：创建指定python版本的虚拟环境
uv venv --python=3.10.16 --seed

# 创建虚拟环境并安装依赖
uv sync

# 激活虚拟环境
# Linux/macOS:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate
```

#### 安装特定模块依赖

项目支持按需安装不同模块的依赖。

```shell
# 安装基本依赖
uv sync

# 安装channel模块的额外依赖
uv sync --extra channel

# 安装所有可选依赖
uv sync --all-extras
```

### 3. 运行示例

#### 获取数据

```python
from uquant.utils.data_fetcher import DataFetcher

fetcher = DataFetcher()
df = fetcher.fetch_etf_daily_data('510300.SH')
```

#### 运行回测

```python
from uquant.backtest.run_backtest import run_single_backtest
from uquant.strategies.etf_strategy import MACrossStrategy

stats = run_single_backtest(
    symbol='510300.SH',
    strategy_class=MACrossStrategy,
    fast_period=10,
    slow_period=30,
    cash=100000,
    start_date='20200101',
    end_date='20241231'
)
```

#### 生成交易信号

```python
from uquant.signals.generate_signal import SignalManager

manager = SignalManager()
signals = manager.update_signals()

# 获取买入信号
buy_signals = manager.get_buy_signals()
for s in buy_signals:
    print(f"{s['symbol']}: {s['strategy']}策略")
```

## 📊 功能模块

### 1. 数据获取 (utils/data_fetcher.py)

- 从 akshare 获取 ETF 日线数据
- 支持前复权、后复权、不复权
- 批量获取并保存为 CSV

```python
# 批量获取所有 ETF 数据
data_dict = fetcher.fetch_all_etf_data(save_to_csv=True)
```

### 2. 技术指标 (utils/indicators.py)

支持的技术指标：
- MA（移动平均线）
- EMA（指数移动平均线）
- MACD
- RSI
- KDJ
- Bollinger Bands（布林带）
- Volatility（波动率）

```python
from uquant.utils.indicators import TechnicalIndicators

df_with_indicators = TechnicalIndicators.add_all_indicators(df)
```

### 3. 策略模块 (strategies/etf_strategy.py)

内置策略：
- **均线交叉策略 (MACrossStrategy)**: 金叉买入，死叉卖出
- **Dual Thrust 策略**: 双阈值突破策略
- **RSI 策略**: 超买超卖反转策略

自定义策略示例：

```python
import backtrader as bt

class MyStrategy(bt.Strategy):
    params = (('period', 20),)
    
    def __init__(self):
        self.sma = bt.indicators.SMA(self.data.close, period=self.p.period)
    
    def next(self):
        if not self.position and self.data.close[0] > self.sma[0]:
            self.buy()
        elif self.position and self.data.close[0] < self.sma[0]:
            self.sell()
```

### 4. 回测模块 (backtest/run_backtest.py)

回测功能：
- 基于 Backtrader 引擎
- 自动计算夏普比率、最大回撤等指标
- 支持批量回测
- 自动生成回测图表

```python
from uquant.backtest.run_backtest import BacktestRunner, MACrossStrategy

runner = BacktestRunner(MACrossStrategy, fast_period=10, slow_period=30)
runner.setup_cerebro(cash=100000, commission=0.0003)
runner.add_data(df, name='510300.SH')
runner.run()
runner.get_stats()
runner.print_stats()
runner.plot(filename='backtest_result.png')
```

### 5. 信号生成 (signals/generate_signal.py)

信号功能：
- 每日自动生成交易信号
- 支持多种策略信号
- 导出 Excel 报表
- 信号历史记录

```python
from uquant.signals.generate_signal import SignalManager

manager = SignalManager()
manager.update_signals()

# 查看各类信号
buy_signals = manager.get_buy_signals()
sell_signals = manager.get_sell_signals()

# 导出 Excel
manager.export_to_excel()
```

## 📈 策略示例

### 均线交叉策略

```python
from uquant.strategies.etf_strategy import MACrossStrategy
from uquant.backtest.run_backtest import run_single_backtest

stats = run_single_backtest(
    symbol='510300.SH',
    strategy_class=MACrossStrategy,
    fast_period=10,    # 快速均线
    slow_period=30,    # 慢速均线
    cash=100000
)
```

### Dual Thrust 策略

```python
from uquant.strategies.etf_strategy import DualThrustStrategy

stats = run_single_backtest(
    symbol='510500.SH',
    strategy_class=DualThrustStrategy,
    lookback_period=4,
    k1=0.6,
    k2=0.6,
    cash=100000
)
```

## 📝 Jupyter Notebook 教程

在 `notebooks/` 目录下提供了完整的教程：

- `uquant_tutorial.ipynb` - 入门教程，包含数据获取、指标计算、回测和信号生成的完整示例

启动 Jupyter：

```bash
cd uquant/notebooks
jupyter notebook
```

## 🔧 配置说明

在 `config/settings.py` 中可以配置：

- **ETF_POOL**: ETF 池列表
- **DATA_DIR**: 数据存储路径
- **LOG_LEVEL**: 日志级别
- **BACKTEST_***: 回测参数（资金、手续费、滑点等）
- **AKSHARE_***: 数据获取日期范围

## 📊 输出结果

### 回测统计指标

- 初始资金 / 最终市值
- 总收益 / 收益率 / 年化收益
- 夏普比率
- 最大回撤
- 交易次数 / 胜率

### 信号输出

信号包含以下字段：
- `symbol`: ETF 代码
- `date`: 信号日期
- `signal`: BUY/SELL/HOLD
- `price`: 当前价格
- `strategy`: 策略类型
- `reason`: 信号原因

## 🎯 最佳实践

1. **数据更新**: 每日收盘后运行数据获取脚本
2. **信号生成**: 定时任务自动生成次日交易信号
3. **策略优化**: 使用不同参数组合进行回测对比
4. **风险控制**: 设置止损止盈，控制仓位
5. **日志记录**: 所有操作自动记录日志到 `logs/` 目录

## 🚨 注意事项

1. 本框架仅供研究学习使用，不构成投资建议
2. 回测结果不代表未来收益
3. 实盘交易需考虑更多因素（流动性、冲击成本等）
4. 请确保有足够的磁盘空间存储历史数据

## 📚 依赖库说明

- **loguru**: 日志记录
- **akshare**: 金融数据接口
- **backtrader**: 回测框架
- **pandas/numpy**: 数据处理
- **matplotlib/seaborn**: 数据可视化
- **pandas-ta**: 技术分析指标（可选）

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License
