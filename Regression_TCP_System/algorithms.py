"""
回归测试优先级算法实现
包含RETECS算法、Pointwise算法和贪心选择算法
"""

from models import PriorityResult
import math
from itertools import combinations

# 可选依赖导入
try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False
    print("⚠️  numpy未安装，部分高级功能可能受限")

try:
    from sklearn.preprocessing import MinMaxScaler
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False
    print("⚠️  scikit-learn未安装，使用简化的数据预处理")


class RETECSAlgorithm:
    """
    RETECS (Regression Test Execution Cost and Effectiveness Selection) 算法
    基于回归测试执行成本和有效性的选择算法
    """
    
    def __init__(self, config):
        self.config = config
        self.weights = config.weights
        
    def calculate_score(self, test_case):
        """计算RETECS算法的优先级分数"""
        
        # 1. 业务影响度 (Business Impact)
        business_impact = self._calculate_business_impact(test_case)
        
        # 2. 缺陷历史 (Defect History)
        defect_history = self._calculate_defect_history(test_case)
        
        # 3. 需求变更频率 (Requirement Change)
        requirement_change = self._calculate_requirement_change(test_case)
        
        # 4. 执行频率 (Execution Frequency)
        execution_frequency = self._calculate_execution_frequency(test_case)
        
        # 加权计算总分
        total_score = (
            business_impact * self.weights.get('business_impact', 0.4) +
            defect_history * self.weights.get('defect_history', 0.3) +
            requirement_change * self.weights.get('requirement_change', 0.2) +
            execution_frequency * self.weights.get('execution_frequency', 0.1)
        )
        
        return min(total_score, 1.0)
    
    def _calculate_business_impact(self, test_case):
        """计算业务影响度"""
        # 基于模块的核心程度
        core_modules = ['支付', '登录', '订单', '用户管理', '支付系统', '认证']
        if test_case.module in core_modules:
            base_score = 0.9
        else:
            base_score = 0.3
            
        # 基于需求ID的业务价值（如果有的话）
        if hasattr(test_case, 'business_impact_score'):
            base_score = max(base_score, test_case.business_impact_score)
            
        return base_score
    
    def _calculate_defect_history(self, test_case):
        """计算缺陷历史分数"""
        # 缺陷数量越多，优先级越高
        max_defects = 20  # 假设最大缺陷数
        return min(test_case.defect_count / max_defects, 1.0)
    
    def _calculate_requirement_change(self, test_case):
        """计算需求变更分数"""
        # 最近是否有变更
        if test_case.change_recently:
            return 1.0
        else:
            return 0.2
    
    def _calculate_execution_frequency(self, test_case):
        """计算执行频率分数（执行频率越低，优先级越高）"""
        max_frequency = 10  # 假设最大执行频率
        return 1.0 - min(test_case.execution_frequency / max_frequency, 1.0)
    
    def get_priority(self, score):
        """根据分数确定优先级等级"""
        if score >= 0.7:
            return "P1"
        elif score >= 0.4:
            return "P2"
        else:
            return "P3"
    
    def prioritize(self, test_cases):
        """对测试用例进行优先级排序"""
        results = []
        for case in test_cases:
            score = self.calculate_score(case)
            priority = self.get_priority(score)
            results.append(PriorityResult(case, score, priority))
        
        return sorted(results, key=lambda x: x.score, reverse=True)


class PointwiseAlgorithm:
    """
    Pointwise算法
    基于点对点比较的排序算法，考虑测试用例的多个维度特征
    """
    
    def __init__(self, config):
        self.config = config
        self.weights = config.weights
        if HAS_SKLEARN:
            self.scaler = MinMaxScaler()
        else:
            self.scaler = None
        
    def calculate_score(self, test_case):
        """计算Pointwise算法的优先级分数"""  #pointwise算法计算
        
        # 1. 复杂度分数 (Complexity Score)
        complexity = self._calculate_complexity(test_case)
        
        # 2. 覆盖度分数 (Coverage Score)  
        coverage = self._calculate_coverage(test_case)
        
        # 3. 风险分数 (Risk Score)
        risk = self._calculate_risk(test_case)
        
        # 4. 频率分数 (Frequency Score)
        frequency = self._calculate_frequency(test_case)
        
        # 加权计算总分
        total_score = (
            complexity * self.weights.get('complexity', 0.3) +
            coverage * self.weights.get('coverage', 0.3) +
            risk * self.weights.get('risk', 0.25) +
            frequency * self.weights.get('frequency', 0.15)
        )
        
        return min(total_score, 1.0)
    
    def _calculate_complexity(self, test_case):
        """计算测试用例复杂度"""
        # 基于步骤数量和模块复杂度
        step_count = len(test_case.steps.split('\n')) if test_case.steps else 1
        
        # 复杂模块权重更高
        complex_modules = ['支付系统', '订单管理', '用户管理']
        module_weight = 1.2 if test_case.module in complex_modules else 0.8
        
        complexity_score = (step_count / 20.0) * module_weight  # 假设最多20个步骤
        
        if hasattr(test_case, 'complexity_score'):
            complexity_score = max(complexity_score, test_case.complexity_score)
            
        return min(complexity_score, 1.0)
    
    def _calculate_coverage(self, test_case):
        """计算覆盖度分数"""
        # 基于需求覆盖和业务价值
        base_coverage = 0.5
        
        # 核心模块覆盖度更高
        core_modules = ['支付', '登录', '订单', '用户管理']
        if test_case.module in core_modules:
            base_coverage = 0.8
            
        # 如果有需求ID，说明覆盖了特定需求
        if test_case.requirement_id:
            base_coverage += 0.2
            
        return min(base_coverage, 1.0)
    
    def _calculate_risk(self, test_case):
        """计算风险分数"""
        # 基于缺陷历史和模块风险
        defect_risk = min(test_case.defect_count / 15.0, 1.0)
        
        # 高风险模块
        high_risk_modules = ['支付', '支付系统', '认证']
        module_risk = 0.9 if test_case.module in high_risk_modules else 0.4
        
        # 最近变更增加风险
        change_risk = 0.3 if test_case.change_recently else 0.0
        
        total_risk = (defect_risk * 0.5 + module_risk * 0.3 + change_risk * 0.2)
        
        if hasattr(test_case, 'risk_score'):
            total_risk = max(total_risk, test_case.risk_score)
            
        return min(total_risk, 1.0)
    
    def _calculate_frequency(self, test_case):
        """计算频率分数（低频率高优先级）"""
        max_frequency = 15
        return 1.0 - min(test_case.execution_frequency / max_frequency, 1.0)
    
    def get_priority(self, score):
        """根据分数确定优先级等级"""
        if score >= 0.75:
            return "P1"
        elif score >= 0.45:
            return "P2"
        else:
            return "P3"
    
    def prioritize(self, test_cases):
        """对测试用例进行优先级排序"""
        results = []
        for case in test_cases:
            score = self.calculate_score(case)
            priority = self.get_priority(score)
            results.append(PriorityResult(case, score, priority))
        
        return sorted(results, key=lambda x: x.score, reverse=True)


class GreedyAlgorithm:
    """
    贪心选择算法
    基于价值-成本比的贪心策略选择测试用例
    """
    
    def __init__(self, config):
        self.config = config
        self.weights = config.weights
        
    def calculate_score(self, test_case):
        """计算贪心算法的优先级分数"""
        
        # 1. 计算测试价值 (Test Value)
        test_value = self._calculate_test_value(test_case)
        
        # 2. 计算测试成本 (Test Cost)
        test_cost = self._calculate_test_cost(test_case)
        
        # 3. 计算价值-成本比
        if test_cost == 0:
            value_cost_ratio = test_value
        else:
            value_cost_ratio = test_value / test_cost
            
        # 4. 归一化处理
        normalized_score = min(value_cost_ratio / 2.0, 1.0)  # 假设最大比值为2
        
        return normalized_score
    
    def _calculate_test_value(self, test_case):
        """计算测试用例的价值"""
        value_components = []
        
        # 1. 缺陷发现价值
        defect_value = min(test_case.defect_count / 10.0, 1.0) * 0.4
        value_components.append(defect_value)
        
        # 2. 业务价值
        core_modules = ['支付', '登录', '订单', '用户管理', '支付系统', '认证']
        business_value = 0.9 if test_case.module in core_modules else 0.3
        value_components.append(business_value * 0.4)
        
        # 3. 风险缓解价值
        risk_value = 0.8 if test_case.change_recently else 0.2
        value_components.append(risk_value * 0.2)
        
        return sum(value_components)
    
    def _calculate_test_cost(self, test_case):
        """计算测试用例的执行成本"""
        cost_components = []
        
        # 1. 执行时间成本（基于步骤数）
        step_count = len(test_case.steps.split('\n')) if test_case.steps else 1
        execution_cost = min(step_count / 15.0, 1.0)  # 假设最多15个步骤
        cost_components.append(execution_cost * 0.6)
        
        # 2. 维护成本（基于执行频率）
        maintenance_cost = min(test_case.execution_frequency / 10.0, 1.0)
        cost_components.append(maintenance_cost * 0.3)
        
        # 3. 复杂度成本
        complex_modules = ['支付系统', '订单管理', '用户管理']
        complexity_cost = 0.8 if test_case.module in complex_modules else 0.4
        cost_components.append(complexity_cost * 0.1)
        
        total_cost = sum(cost_components)
        return max(total_cost, 0.1)  # 避免成本为0
    
    def get_priority(self, score):
        """根据分数确定优先级等级"""
        if score >= 0.6:
            return "P1"
        elif score >= 0.3:
            return "P2"
        else:
            return "P3"
    
    def prioritize(self, test_cases):
        """对测试用例进行优先级排序"""
        results = []
        for case in test_cases:
            score = self.calculate_score(case)
            priority = self.get_priority(score)
            results.append(PriorityResult(case, score, priority))
        
        # 贪心策略：按价值-成本比排序
        return sorted(results, key=lambda x: x.score, reverse=True)
    
    def select_optimal_subset(self, test_cases, budget_limit=None, coverage_target=0.8):
        """
        贪心选择最优测试用例子集
        
        Args:
            test_cases: 测试用例列表
            budget_limit: 预算限制（可选）
            coverage_target: 覆盖目标（默认80%）
        
        Returns:
            选择的测试用例结果列表
        """
        # 首先计算所有用例的分数
        all_results = self.prioritize(test_cases)
        
        selected_results = []
        total_cost = 0
        covered_modules = set()
        all_modules = set(case.test_case.module for case in all_results)
        
        for result in all_results:
            test_case = result.test_case
            case_cost = self._calculate_test_cost(test_case)
            
            # 检查预算约束
            if budget_limit and (total_cost + case_cost) > budget_limit:
                continue
                
            # 贪心选择：优先选择高价值比的用例
            selected_results.append(result)
            total_cost += case_cost
            covered_modules.add(test_case.module)
            
            # 检查覆盖目标
            coverage_ratio = len(covered_modules) / len(all_modules)
            if coverage_ratio >= coverage_target:
                break
                
        return selected_results


class AlgorithmFactory:
    """算法工厂类"""
    
    @staticmethod
    def create_algorithm(algorithm_type, config):
        """根据算法类型创建对应的算法实例"""
        if algorithm_type == 'RETECS':
            return RETECSAlgorithm(config)
        elif algorithm_type == 'Pointwise':
            return PointwiseAlgorithm(config)
        elif algorithm_type == 'Greedy':
            return GreedyAlgorithm(config)
        else:
            raise ValueError(f"不支持的算法类型: {algorithm_type}")
    
    @staticmethod
    def get_available_algorithms():
        """获取所有可用的算法类型"""
        return ['RETECS', 'Pointwise', 'Greedy']
    
    @staticmethod
    def get_algorithm_description(algorithm_type):
        """获取算法描述"""
        descriptions = {
            'RETECS': 'RETECS算法：基于回归测试执行成本和有效性的选择算法，综合考虑业务影响、缺陷历史、需求变更和执行频率',
            'Pointwise': 'Pointwise算法：基于点对点比较的排序算法，从复杂度、覆盖度、风险和频率多个维度评估测试用例',
            'Greedy': '贪心选择算法：基于价值-成本比的贪心策略，优先选择高价值低成本的测试用例'
        }
        return descriptions.get(algorithm_type, '未知算法')
