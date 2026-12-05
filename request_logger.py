import json
import psycopg2
from psycopg2.extras import Json
import datetime
import logging
import os
from dotenv import load_dotenv

# 加载.env文件
load_dotenv()

# 配置日志
logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    filename=os.getenv('LOG_FILE', 'request_logger.log')
)
logger = logging.getLogger('request_logger')

# 从环境变量读取PostgreSQL连接配置
DB_CONFIG = {
    'dbname': os.getenv('DB_NAME', 'request_logs'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'your_password'),
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5432')
}

class RequestLogger:
    """
    用于记录服务器请求处理信息的类，将数据保存到PostgreSQL数据库
    """
    
    def __init__(self, db_config=None):
        """
        初始化RequestLogger
        
        :param db_config: PostgreSQL数据库连接配置，如果为None则使用默认配置
        """
        self.db_config = db_config or DB_CONFIG
        self._ensure_table_exists()
    
    def _connect_to_db(self):
        """
        连接到PostgreSQL数据库
        
        :return: 数据库连接
        """
        try:
            conn = psycopg2.connect(**self.db_config)
            return conn
        except Exception as e:
            logger.error(f"数据库连接失败: {str(e)}")
            return None
    
    def _ensure_table_exists(self):
        """
        确保日志表存在，如果不存在则创建
        """
        try:
            conn = self._connect_to_db()
            if not conn:
                logger.warning("数据库连接失败，将使用文件记录模式")
                return
            
            try:
                with conn.cursor() as cur:
                    # 检查数据库中是否存在这个表
                    cur.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_schema = 'public'
                        AND table_name = 'request_logs'
                    );
                    """)
                    table_exists = cur.fetchone()[0]
                    
                    if not table_exists:
                        # 表不存在，创建表
                        cur.execute("""
                        CREATE TABLE request_logs (
                            id SERIAL PRIMARY KEY,
                            timestamp TIMESTAMP NOT NULL,
                            endpoint VARCHAR(100) NOT NULL,
                            request_data JSONB NOT NULL,
                            response_data JSONB NOT NULL
                        )
                        """)
                        conn.commit()
                        logger.info("成功创建request_logs表")
            
            except Exception as e:
                conn.rollback()
                logger.error(f"创建表失败: {str(e)}")
            finally:
                conn.close()
        except Exception as e:
            logger.error(f"确保表存在过程中发生错误: {str(e)}")
    
    def log_request(self, endpoint, request_data, response_data):
        """
        记录请求和响应信息
        
        :param endpoint: API端点名称
        :param request_data: 请求数据，包含answer、face等属性
        :param response_data: 服务器返回的响应数据
        :return: 成功返回True，失败返回False
        """
        try:
            conn = self._connect_to_db()
            if not conn:
                # 如果数据库连接失败，记录到文件
                fallback_log = {
                    "timestamp": str(datetime.datetime.now()),
                    "endpoint": endpoint,
                    "request_data": request_data,
                    "response_data": response_data
                }
                with open('request_fallback.log', 'a') as f:
                    f.write(json.dumps(fallback_log) + "\n")
                logger.warning(f"数据库连接失败，已将请求记录到文件: {endpoint}")
                return False
            
            try:
                with conn.cursor() as cur:
                    # 先确保表存在
                    self._ensure_table_exists()
                    
                    cur.execute(
                        """
                        INSERT INTO request_logs (timestamp, endpoint, request_data, response_data)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (
                            datetime.datetime.now(),
                            endpoint,
                            Json(request_data),
                            Json(response_data)
                        )
                    )
                conn.commit()
                logger.info(f"成功记录请求: {endpoint}")
                return True
            except Exception as e:
                conn.rollback()
                logger.error(f"记录请求失败: {str(e)}")
                
                # 数据库操作失败，记录到文件作为后备
                fallback_log = {
                    "timestamp": str(datetime.datetime.now()),
                    "endpoint": endpoint,
                    "request_data": request_data,
                    "response_data": response_data
                }
                with open('request_fallback.log', 'a') as f:
                    f.write(json.dumps(fallback_log) + "\n")
                logger.warning(f"数据库操作失败，已将请求记录到文件: {endpoint}")
                
                return False
            finally:
                conn.close()
        except Exception as e:
            logger.error(f"记录请求时发生未预期的错误: {str(e)}")
            return False
