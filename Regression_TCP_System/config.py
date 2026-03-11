import os


class Config:
    SECRET_KEY = 'your-secret-key-here'
    
    # MySQL数据库配置
    MYSQL_CONFIG = {
        'host': 'localhost',
        'port': 3306,
        'user': 'root',
        'password': 'root',  # 请修改为您的MySQL密码
        'database': 'priority_test_system',
        'charset': 'utf8mb4'
    }
    
    
    UPLOAD_FOLDER = 'data/uploads'
    EXPORT_FOLDER = 'data/export'

    DEFAULT_WEIGHTS = {
        'business_impact': 0.4,
        'defect_history': 0.3,
        'requirement_change': 0.2,
        'execution_frequency': 0.1
    }

    CORE_MODULES = ['支付', '登录', '订单', '用户管理', '支付系统', '认证']
    
    # 算法类型配置
    ALGORITHM_TYPES = {
        'RETECS': 'RETECS算法',
        'Pointwise': 'Pointwise算法', 
        'Greedy': '贪心选择算法'
    }

    @staticmethod
    def init_app(app):
        for folder in [Config.UPLOAD_FOLDER, Config.EXPORT_FOLDER]:
            if not os.path.exists(folder):
                os.makedirs(folder)