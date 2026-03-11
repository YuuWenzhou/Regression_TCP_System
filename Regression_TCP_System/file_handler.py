import pandas as pd
import csv
from models import TestCase
from datetime import datetime, timedelta


class FileHandler:
    @staticmethod
    def import_from_csv(file_path):
        test_cases = []
        try:
            df = pd.read_csv(file_path)
            for _, row in df.iterrows():
                # 检查需求是否近期变更（简化逻辑：需求ID包含当前年份）
                current_year = datetime.now().year
                change_recently = str(current_year) in str(row.get('requirement_id', ''))

                test_case = TestCase(
                    case_id=str(row.get('case_id', '')),
                    name=str(row.get('name', '')),
                    module=str(row.get('module', '')),
                    steps=str(row.get('steps', '')),
                    defect_count=int(row.get('defect_count', 0)),
                    requirement_id=str(row.get('requirement_id', '')),
                    last_executed=str(row.get('last_executed', '')),
                    execution_frequency=int(row.get('execution_frequency', 0)),
                    change_recently=change_recently
                )
                test_cases.append(test_case)
            return test_cases, None
        except Exception as e:
            return None, str(e)

    @staticmethod
    def export_to_csv(results, output_path):
        try:
            data = [result.to_dict() for result in results]
            df = pd.DataFrame(data)
            df.to_csv(output_path, index=False, encoding='utf-8-sig')
            return True, None
        except Exception as e:
            return False, str(e)

    @staticmethod
    def export_to_excel(results, output_path):
        try:
            data = [result.to_dict() for result in results]
            df = pd.DataFrame(data)
            df.to_excel(output_path, index=False)
            return True, None
        except Exception as e:
            return False, str(e)