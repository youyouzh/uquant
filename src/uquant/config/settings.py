"""
ETF 量化配置设置
"""
import os
from pathlib import Path
from loguru import logger


class Settings:
    """ETF 量化配置类"""
    
    # 项目根目录
    BASE_DIR = Path(__file__).resolve().parent.parent
    
    # 数据目录
    DATA_DIR = BASE_DIR / "data"
    RAW_DATA_DIR = DATA_DIR / "raw"
    PROCESSED_DATA_DIR = DATA_DIR / "processed"
    
    # 日志配置
    LOG_LEVEL = "INFO"
    LOG_FORMAT = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} - {message}"
    LOG_FILE = BASE_DIR / "logs" / "etf_quant_{time:YYYY-MM-DD}.log"
    
    # ETF 池配置（示例）
    ETF_POOL = [
        "510300.SH",  # 沪深 300ETF
        "510500.SH",  # 中证 500ETF
        "512880.SH",  # 证券 ETF
        "512660.SH",  # 军工 ETF
        "518880.SH",  # 黄金 ETF
        "159915.SZ",  # 创业板 ETF
        "513100.SH",  # 纳指 ETF
        "513500.SH",  # 标普 500ETF
    ]
    
    # 数据获取参数
    AKSHARE_START_DATE = "20200101"
    AKSHARE_END_DATE = "20241231"
    
    # 回测参数
    BACKTEST_START_DATE = "2020-01-01"
    BACKTEST_END_DATE = "2024-12-31"
    BACKTEST_CASH = 1000000  # 初始资金
    BACKTEST_COMMISSION = 0.0003  # 手续费率（万分之三）
    BACKTEST_SLIPPAGE = 0.001  # 滑点（千分之一）
    
    def __init__(self):
        """初始化配置"""
        self._create_dirs()
        self._setup_logger()
    
    def _create_dirs(self):
        """创建必要的目录"""
        for dir_path in [self.RAW_DATA_DIR, self.PROCESSED_DATA_DIR, self.BASE_DIR / "logs"]:
            dir_path.mkdir(parents=True, exist_ok=True)
    
    def _setup_logger(self):
        """配置日志记录器"""
        logger.remove()  # 移除默认处理器
        
        # 添加控制台输出
        logger.add(
            lambda msg: print(msg),
            level=self.LOG_LEVEL,
            format=self.LOG_FORMAT,
            colorize=True,
        )
        
        # 添加文件输出
        logger.add(
            str(self.LOG_FILE),
            level=self.LOG_LEVEL,
            format=self.LOG_FORMAT,
            rotation="1 day",
            retention="30 days",
            compression="zip",
        )
    
    def get_etf_list(self):
        """获取 ETF 列表"""
        return self.ETF_POOL.copy()
    
    def update_etf_pool(self, new_pool: list):
        """更新 ETF 池"""
        self.ETF_POOL = new_pool
        logger.info(f"ETF 池已更新：{len(new_pool)} 只 ETF")


# 全局配置实例
settings = Settings()
