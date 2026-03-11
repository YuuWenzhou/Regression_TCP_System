import pymysql
import json
from datetime import datetime
from models import User, PriorityConfig
from config import Config
import uuid


class MySQLDatabase:
    def __init__(self):
        self.config = Config.MYSQL_CONFIG
        self.connection = None
        self.init_connection()

    def init_connection(self):
        """初始化MySQL数据库连接"""
        try:
            self.connection = pymysql.connect(
                host=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database'],
                charset=self.config['charset'],
                autocommit=True
            )
            print("MySQL数据库连接成功")
        except Exception as e:
            print(f"MySQL数据库连接失败: {e}")
            raise

    def get_connection(self):
        """获取数据库连接，如果连接断开则重新连接"""
        try:
            if self.connection is None or not self.connection.open:
                self.init_connection()
            return self.connection
        except:
            self.init_connection()
            return self.connection

    def execute_query(self, query, params=None, fetch_one=False, fetch_all=True):
        """执行SQL查询"""
        try:
            conn = self.get_connection()
            with conn.cursor() as cursor:
                cursor.execute(query, params or ())
                if fetch_one:
                    return cursor.fetchone()
                elif fetch_all:
                    return cursor.fetchall()
                else:
                    return cursor.rowcount
        except Exception as e:
            print(f"执行SQL查询失败: {e}")
            raise

    def execute_insert(self, query, params=None):
        """执行插入操作并返回插入的ID"""
        try:
            conn = self.get_connection()
            with conn.cursor() as cursor:
                cursor.execute(query, params or ())
                return cursor.lastrowid
        except Exception as e:
            print(f"执行插入操作失败: {e}")
            raise

    # 用户管理相关方法
    def get_user(self, username):
        """根据用户名获取用户"""
        query = "SELECT id, username, password, role FROM users WHERE username = %s AND is_active = TRUE"
        user_data = self.execute_query(query, (username,), fetch_one=True)
        
        if user_data:
            return User(user_data[0], user_data[1], user_data[2], user_data[3])
        return None

    def get_user_by_id(self, user_id):
        """根据用户ID获取用户"""
        query = "SELECT id, username, password, role FROM users WHERE id = %s AND is_active = TRUE"
        user_data = self.execute_query(query, (user_id,), fetch_one=True)
        
        if user_data:
            return User(user_data[0], user_data[1], user_data[2], user_data[3])
        return None

    def create_user(self, username, password, role, email=None, full_name=None):
        """创建新用户"""
        query = """
            INSERT INTO users (username, password, role, email, full_name) 
            VALUES (%s, %s, %s, %s, %s)
        """
        return self.execute_insert(query, (username, password, role, email, full_name))

    # 配置管理相关方法
    def save_config(self, config_name, algorithm_type, weights, description=None, created_by=None):
        """保存优先级配置"""
        query = """
            INSERT INTO priority_configs (config_name, algorithm_type, weights, description, created_by) 
            VALUES (%s, %s, %s, %s, %s)
        """
        weights_json = json.dumps(weights) if isinstance(weights, dict) else weights
        return self.execute_insert(query, (config_name, algorithm_type, weights_json, description, created_by))

    def get_latest_config(self, algorithm_type=None):
        """获取最新的配置"""
        try:
            if algorithm_type:
                query = """
                    SELECT id, config_name, algorithm_type, weights, description 
                    FROM priority_configs 
                    WHERE algorithm_type = %s AND is_active = TRUE 
                    ORDER BY created_at DESC LIMIT 1
                """
                config_data = self.execute_query(query, (algorithm_type,), fetch_one=True)
            else:
                query = """
                    SELECT id, config_name, algorithm_type, weights, description 
                    FROM priority_configs 
                    WHERE is_active = TRUE 
                    ORDER BY created_at DESC LIMIT 1
                """
                config_data = self.execute_query(query, fetch_one=True)

            if config_data:
                # 处理JSON数据
                if isinstance(config_data[3], str):
                    weights = json.loads(config_data[3])
                elif isinstance(config_data[3], dict):
                    weights = config_data[3]
                else:
                    # 默认权重
                    weights = {
                        'business_impact': 0.4,
                        'defect_history': 0.3,
                        'requirement_change': 0.2,
                        'execution_frequency': 0.1
                    }
                
                config = PriorityConfig(weights=weights)
                config.id = config_data[0]
                config.config_name = config_data[1] if len(config_data) > 1 else '默认配置'
                config.algorithm_type = config_data[2] if len(config_data) > 2 else 'RETECS'
                config.description = config_data[4] if len(config_data) > 4 else '默认配置'
                return config
            
            # 如果没有配置，返回默认配置
            return PriorityConfig()
            
        except Exception as e:
            print(f"获取配置失败: {e}")
            return PriorityConfig()  # 返回默认配置

    def get_configs_by_algorithm(self, algorithm_type):
        """获取指定算法类型的所有配置"""
        query = """
            SELECT id, config_name, algorithm_type, weights, description, created_at 
            FROM priority_configs 
            WHERE algorithm_type = %s AND is_active = TRUE 
            ORDER BY created_at DESC
        """
        return self.execute_query(query, (algorithm_type,))

    # 测试用例管理相关方法
    def save_test_case(self, test_case):
        """保存测试用例"""
        query = """
            INSERT INTO test_cases 
            (case_id, name, module, steps, defect_count, requirement_id, 
             last_executed, execution_frequency, change_recently, 
             business_impact_score, complexity_score, risk_score)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
            name = VALUES(name), module = VALUES(module), steps = VALUES(steps),
            defect_count = VALUES(defect_count), requirement_id = VALUES(requirement_id),
            last_executed = VALUES(last_executed), execution_frequency = VALUES(execution_frequency),
            change_recently = VALUES(change_recently), business_impact_score = VALUES(business_impact_score),
            complexity_score = VALUES(complexity_score), risk_score = VALUES(risk_score),
            updated_at = CURRENT_TIMESTAMP
        """
        return self.execute_insert(query, (
            test_case.case_id, test_case.name, test_case.module, test_case.steps,
            test_case.defect_count, test_case.requirement_id, test_case.last_executed,
            test_case.execution_frequency, test_case.change_recently,
            getattr(test_case, 'business_impact_score', 0.0),
            getattr(test_case, 'complexity_score', 0.0),
            getattr(test_case, 'risk_score', 0.0)
        ))

    def get_test_case_by_id(self, case_id):
        """根据case_id获取测试用例"""
        query = "SELECT * FROM test_cases WHERE case_id = %s"
        return self.execute_query(query, (case_id,), fetch_one=True)

    # 优先级历史记录相关方法
    def save_priority_history(self, algorithm_type, results, executed_by, config_id=None, description=None):
        """保存优先级计算历史记录"""
        session_id = str(uuid.uuid4())
        
        # 统计各优先级数量
        p1_count = sum(1 for r in results if r.get('priority') == 'P1')
        p2_count = sum(1 for r in results if r.get('priority') == 'P2')
        p3_count = sum(1 for r in results if r.get('priority') == 'P3')
        
        # 插入历史记录
        history_query = """
            INSERT INTO priority_history 
            (session_id, config_id, algorithm_type, executed_by, total_cases, 
             p1_count, p2_count, p3_count, description)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        history_id = self.execute_insert(history_query, (
            session_id, config_id, algorithm_type, executed_by, len(results),
            p1_count, p2_count, p3_count, description
        ))
        
        # 保存详细结果
        if history_id:
            self.save_priority_results(history_id, results)
            
        return history_id, session_id

    def save_priority_results(self, history_id, results):
        """保存优先级计算详细结果"""
        results_query = """
            INSERT INTO priority_results 
            (history_id, test_case_id, calculated_score, priority_level, rank_order, algorithm_details)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        
        for i, result in enumerate(results, 1):
            try:
                # 处理字典格式的结果数据
                case_id = result.get('case_id')
                name = result.get('name')
                module = result.get('module')
                score = result.get('score', 0)
                priority = result.get('priority', 'P3')
                defect_count = result.get('defect_count', 0)
                
                if not case_id:
                    print(f"跳过无效结果: {result}")
                    continue
                
                # 创建测试用例对象用于保存
                from models import TestCase
                test_case = TestCase(
                    case_id=case_id,
                    name=name or f'用例{case_id}',
                    module=module or '未知模块',
                    steps='',
                    defect_count=defect_count,
                    requirement_id='',
                    last_executed='2023-01-01',
                    execution_frequency=1
                )
                
                # 保存测试用例
                self.save_test_case(test_case)
                
                # 获取测试用例的数据库ID
                case_db_data = self.get_test_case_by_id(case_id)
                if case_db_data:
                    test_case_db_id = case_db_data[0]  # ID是第一列
                    
                    algorithm_details = {
                        'case_id': case_id,
                        'name': name,
                        'module': module,
                        'defect_count': defect_count
                    }
                    
                    self.execute_insert(results_query, (
                        history_id, test_case_db_id, score,
                        priority, i, json.dumps(algorithm_details)
                    ))
                    
            except Exception as e:
                print(f"保存结果失败 {i}: {e}")
                continue

    def get_priority_history(self, limit=10, algorithm_type=None, executed_by=None):
        """获取优先级计算历史记录"""
        query = """
            SELECT h.id, h.session_id, h.algorithm_type, h.executed_by, h.execution_time,
                   h.total_cases, h.p1_count, h.p2_count, h.p3_count, h.description,
                   u.username, c.config_name
            FROM priority_history h
            LEFT JOIN users u ON h.executed_by = u.id
            LEFT JOIN priority_configs c ON h.config_id = c.id
        """
        
        conditions = []
        params = []
        
        if algorithm_type:
            conditions.append("h.algorithm_type = %s")
            params.append(algorithm_type)
            
        if executed_by:
            conditions.append("h.executed_by = %s")
            params.append(executed_by)
            
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
            
        query += " ORDER BY h.execution_time DESC"
        
        if limit:
            query += f" LIMIT {limit}"
            
        return self.execute_query(query, params)

    def get_priority_results_by_history_id(self, history_id):
        """根据历史记录ID获取详细结果"""
        query = """
            SELECT pr.calculated_score, pr.priority_level, pr.rank_order, 
                   pr.algorithm_details, tc.case_id, tc.name, tc.module
            FROM priority_results pr
            JOIN test_cases tc ON pr.test_case_id = tc.id
            WHERE pr.history_id = %s
            ORDER BY pr.rank_order
        """
        return self.execute_query(query, (history_id,))

    # 需求管理相关方法
    def save_requirement(self, requirement_id, requirement_name, priority='Medium', business_value=0.5, is_core=False):
        """保存需求信息"""
        query = """
            INSERT INTO requirements (requirement_id, requirement_name, priority, business_value, is_core)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
            requirement_name = VALUES(requirement_name), priority = VALUES(priority),
            business_value = VALUES(business_value), is_core = VALUES(is_core),
            updated_at = CURRENT_TIMESTAMP
        """
        return self.execute_insert(query, (requirement_id, requirement_name, priority, business_value, is_core))

    def get_requirements(self):
        """获取所有需求"""
        query = "SELECT * FROM requirements ORDER BY is_core DESC, business_value DESC"
        return self.execute_query(query)

    def get_core_requirements_coverage(self):
        """获取核心需求的测试覆盖情况"""
        query = """
            SELECT r.requirement_id, r.requirement_name, r.business_value,
                   COUNT(tcr.test_case_id) as test_case_count,
                   GROUP_CONCAT(tc.case_id) as covered_cases
            FROM requirements r
            LEFT JOIN test_case_requirements tcr ON r.id = tcr.requirement_id
            LEFT JOIN test_cases tc ON tcr.test_case_id = tc.id
            WHERE r.is_core = TRUE
            GROUP BY r.id, r.requirement_id, r.requirement_name, r.business_value
            ORDER BY r.business_value DESC
        """
        return self.execute_query(query)

    def get_history(self):
        """获取历史记录"""
        try:
            return self.get_priority_history(limit=50)
        except:
            return []
    
    def save_history(self, results, executed_by, config_id=None):
        """保存历史记录"""
        try:
            return self.save_priority_history(
                algorithm_type='RETECS',
                results=results,
                executed_by=1,  # 默认用户ID
                config_id=config_id,
                description='历史记录'
            )
        except Exception as e:
            print(f"保存历史记录失败: {e}")
            return None

    def close_connection(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            self.connection = None
