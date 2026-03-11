-- 优先级测试系统数据库建库建表脚本
-- 创建数据库
CREATE DATABASE IF NOT EXISTS priority_test_system DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE priority_test_system;

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('admin', 'tester', 'product_manager') NOT NULL,
    email VARCHAR(100),
    full_name VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- 优先级配置表
CREATE TABLE IF NOT EXISTS priority_configs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    config_name VARCHAR(100) NOT NULL,
    algorithm_type ENUM('RETECS', 'Pointwise', 'Greedy') NOT NULL DEFAULT 'RETECS',
    weights JSON NOT NULL,
    description TEXT,
    created_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- 测试用例表
CREATE TABLE IF NOT EXISTS test_cases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    case_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    module VARCHAR(100) NOT NULL,
    steps TEXT,
    defect_count INT DEFAULT 0,
    requirement_id VARCHAR(50),
    last_executed DATETIME,
    execution_frequency INT DEFAULT 0,
    change_recently BOOLEAN DEFAULT FALSE,
    business_impact_score DECIMAL(3,2) DEFAULT 0.00,
    complexity_score DECIMAL(3,2) DEFAULT 0.00,
    risk_score DECIMAL(3,2) DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 优先级计算历史记录表
CREATE TABLE IF NOT EXISTS priority_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL,
    config_id INT,
    algorithm_type ENUM('RETECS', 'Pointwise', 'Greedy') NOT NULL,
    executed_by INT,
    execution_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_cases INT DEFAULT 0,
    p1_count INT DEFAULT 0,
    p2_count INT DEFAULT 0,
    p3_count INT DEFAULT 0,
    description TEXT,
    FOREIGN KEY (config_id) REFERENCES priority_configs(id),
    FOREIGN KEY (executed_by) REFERENCES users(id)
);

-- 优先级结果详情表
CREATE TABLE IF NOT EXISTS priority_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    history_id INT,
    test_case_id INT,
    calculated_score DECIMAL(5,3) NOT NULL,
    priority_level ENUM('P1', 'P2', 'P3') NOT NULL,
    rank_order INT,
    algorithm_details JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (history_id) REFERENCES priority_history(id) ON DELETE CASCADE,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id)
);

-- 需求关联表
CREATE TABLE IF NOT EXISTS requirements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    requirement_id VARCHAR(50) UNIQUE NOT NULL,
    requirement_name VARCHAR(200) NOT NULL,
    priority ENUM('High', 'Medium', 'Low') DEFAULT 'Medium',
    business_value DECIMAL(3,2) DEFAULT 0.50,
    is_core BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 测试用例与需求关联表
CREATE TABLE IF NOT EXISTS test_case_requirements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    test_case_id INT,
    requirement_id INT,
    coverage_type ENUM('Full', 'Partial', 'Related') DEFAULT 'Full',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
    FOREIGN KEY (requirement_id) REFERENCES requirements(id) ON DELETE CASCADE,
    UNIQUE KEY unique_case_req (test_case_id, requirement_id)
);

-- 算法配置参数表
CREATE TABLE IF NOT EXISTS algorithm_parameters (
    id INT AUTO_INCREMENT PRIMARY KEY,
    algorithm_type ENUM('RETECS', 'Pointwise', 'Greedy') NOT NULL,
    parameter_name VARCHAR(50) NOT NULL,
    parameter_value JSON NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_algo_param (algorithm_type, parameter_name)
);

-- 插入默认用户数据
INSERT IGNORE INTO users (username, password, role, email, full_name) VALUES
('admin', 'admin123', 'admin', 'admin@company.com', '系统管理员'),
('tester1', 'tester123', 'tester', 'tester1@company.com', '测试工程师1'),
('tester2', 'tester123', 'tester', 'tester2@company.com', '测试工程师2'),
('pm1', 'pm123', 'product_manager', 'pm1@company.com', '产品经理1'),
('pm2', 'pm123', 'product_manager', 'pm2@company.com', '产品经理2');

-- 插入默认优先级配置
INSERT IGNORE INTO priority_configs (config_name, algorithm_type, weights, description, created_by) VALUES
('默认RETECS配置', 'RETECS', '{"business_impact": 0.4, "defect_history": 0.3, "requirement_change": 0.2, "execution_frequency": 0.1}', 'RETECS算法默认权重配置', 1),
('默认Pointwise配置', 'Pointwise', '{"complexity": 0.3, "coverage": 0.3, "risk": 0.25, "frequency": 0.15}', 'Pointwise算法默认权重配置', 1),
('默认贪心配置', 'Greedy', '{"value_ratio": 0.6, "cost_ratio": 0.4}', '贪心算法默认权重配置', 1);

-- 插入默认需求数据
INSERT IGNORE INTO requirements (requirement_id, requirement_name, priority, business_value, is_core) VALUES
('REQ001', '用户登录功能', 'High', 0.95, TRUE),
('REQ002', '支付系统', 'High', 0.98, TRUE),
('REQ003', '订单管理', 'High', 0.90, TRUE),
('REQ004', '用户管理', 'Medium', 0.75, TRUE),
('REQ005', '数据统计', 'Medium', 0.60, FALSE),
('REQ006', '系统设置', 'Low', 0.40, FALSE);

-- 插入算法默认参数
INSERT IGNORE INTO algorithm_parameters (algorithm_type, parameter_name, parameter_value, description) VALUES
('RETECS', 'weight_config', '{"business_impact": 0.4, "defect_history": 0.3, "requirement_change": 0.2, "execution_frequency": 0.1}', 'RETECS算法权重配置'),
('RETECS', 'priority_thresholds', '{"P1": 0.7, "P2": 0.4, "P3": 0.0}', 'RETECS算法优先级阈值'),
('Pointwise', 'weight_config', '{"complexity": 0.3, "coverage": 0.3, "risk": 0.25, "frequency": 0.15}', 'Pointwise算法权重配置'),
('Pointwise', 'ranking_method', '"pairwise_comparison"', 'Pointwise算法排序方法'),
('Greedy', 'selection_strategy', '"value_cost_ratio"', '贪心算法选择策略'),
('Greedy', 'optimization_target', '"maximum_coverage"', '贪心算法优化目标');

-- 创建索引以提高查询性能
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_test_cases_case_id ON test_cases(case_id);
CREATE INDEX idx_test_cases_module ON test_cases(module);
CREATE INDEX idx_priority_history_session ON priority_history(session_id);
CREATE INDEX idx_priority_history_executed_by ON priority_history(executed_by);
CREATE INDEX idx_priority_results_history_id ON priority_results(history_id);
CREATE INDEX idx_priority_results_priority ON priority_results(priority_level);
CREATE INDEX idx_requirements_req_id ON requirements(requirement_id);
CREATE INDEX idx_requirements_priority ON requirements(priority);
