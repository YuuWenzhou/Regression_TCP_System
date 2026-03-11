from models import PriorityResult
from config import Config
from algorithms import AlgorithmFactory


class PriorityCalculator:
    def __init__(self, config, algorithm_type='RETECS'):
        self.config = config
        self.algorithm_type = algorithm_type
        self.weights = config.weights
        self.algorithm = AlgorithmFactory.create_algorithm(algorithm_type, config)

    def calculate_score(self, test_case):
        """使用指定算法计算优先级分数"""
        return self.algorithm.calculate_score(test_case)

    def get_priority(self, score):
        """使用指定算法获取优先级等级"""
        return self.algorithm.get_priority(score)

    def prioritize(self, test_cases):
        """使用指定算法对测试用例进行优先级排序"""
        return self.algorithm.prioritize(test_cases)
    
    def set_algorithm(self, algorithm_type):
        """动态切换算法"""
        self.algorithm_type = algorithm_type
        self.algorithm = AlgorithmFactory.create_algorithm(algorithm_type, self.config)
    
    def get_algorithm_info(self):
        """获取当前算法信息"""
        return {
            'type': self.algorithm_type,
            'description': AlgorithmFactory.get_algorithm_description(self.algorithm_type),
            'weights': self.weights
        }
    
    @staticmethod
    def get_available_algorithms():
        """获取所有可用算法"""
        return AlgorithmFactory.get_available_algorithms()
    
    # 保持向后兼容的原始方法（使用RETECS算法）
    def calculate_score_legacy(self, test_case):
        """原始的分数计算方法（保持向后兼容）"""
        # 业务影响度
        biz_impact = 1.0 if test_case.module in Config.CORE_MODULES else 0.3

        # 缺陷历史
        defect_score = min(test_case.defect_count / 10.0, 1.0)

        # 需求变更（简化逻辑）
        change_score = 1.0 if test_case.change_recently else 0.2

        # 执行频率（越低越优先）
        freq_score = 1.0 - min(test_case.execution_frequency / 3.0, 1.0)

        total_score = (
                biz_impact * self.weights['business_impact'] +
                defect_score * self.weights['defect_history'] +
                change_score * self.weights['requirement_change'] +
                freq_score * self.weights['execution_frequency']
        )

        return min(total_score, 1.0)