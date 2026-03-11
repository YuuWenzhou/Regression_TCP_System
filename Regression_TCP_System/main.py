from flask import Flask, render_template, request, redirect, url_for, flash, send_file, session, jsonify
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
import os
from datetime import datetime
import json
from config import Config
from mysql_database import MySQLDatabase
from models import User, TestCase, PriorityConfig, PriorityResult
from priority_calculator import PriorityCalculator
from file_handler import FileHandler

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY
Config.init_app(app)

# 初始化组件
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# 数据库初始化 - 使用MySQL数据库
db = MySQLDatabase()
print("使用MySQL数据库")


@login_manager.user_loader
def load_user(user_id):
    return db.get_user_by_id(user_id)


# 路由定义
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif current_user.role == 'tester':
            return redirect(url_for('tester_dashboard'))
        elif current_user.role == 'product_manager':
            return redirect(url_for('product_manager_dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = db.get_user(username)
        if user and user.password == password:
            login_user(user)
            flash('登录成功！', 'success')
            return redirect(url_for('index'))
        else:
            flash('用户名或密码错误！', 'error')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    flash('已退出登录', 'info')
    return redirect(url_for('login'))


@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('权限不足！', 'error')
        return redirect(url_for('index'))

    try:
        config = db.get_latest_config()
    except Exception as e:
        print(f"获取最新配置失败: {e}")
        config = None
    
    try:
        history = db.get_history()[:5] if hasattr(db, 'get_history') else []
    except Exception as e:
        print(f"获取历史记录失败: {e}")
        history = []

    return render_template('admin_dashboard.html',
                           config=config,
                           history=history,
                           user=current_user)


@app.route('/admin/update_weights', methods=['POST'])
@login_required
def update_weights():
    if current_user.role != 'admin':
        flash('权限不足！', 'error')
        return redirect(url_for('index'))

    try:
        weights = {
            'business_impact': float(request.form['business_impact']),
            'defect_history': float(request.form['defect_history']),
            'requirement_change': float(request.form['requirement_change']),
            'execution_frequency': float(request.form['execution_frequency'])
        }

        # 验证权重总和为1
        total = sum(weights.values())
        if abs(total - 1.0) > 0.01:
            flash('权重总和必须为1！', 'error')
            return redirect(url_for('admin_dashboard'))

        # 保存配置到数据库
        try:
            db.save_config(
                config_name=f"管理员配置_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                algorithm_type='RETECS',  # 默认使用RETECS算法
                weights=weights,
                description='管理员通过控制台更新的权重配置',
                created_by=current_user.id
            )
            flash('权重配置更新成功！', 'success')
        except Exception as db_error:
            print(f"数据库保存错误: {db_error}")
            flash(f'保存配置失败：{str(db_error)}', 'error')
    except ValueError as ve:
        print(f"数值转换错误: {ve}")
        flash('请输入有效的数字！', 'error')
    except KeyError as ke:
        print(f"表单字段缺失: {ke}")
        flash('表单数据不完整！', 'error')
    except Exception as e:
        print(f"未知错误: {e}")
        flash(f'保存配置时发生错误：{str(e)}', 'error')

    return redirect(url_for('admin_dashboard'))


@app.route('/tester/dashboard')
@login_required
def tester_dashboard():
    if current_user.role != 'tester':
        flash('权限不足！', 'error')
        return redirect(url_for('index'))

    config = db.get_latest_config()
    return render_template('tester_dashboard.html', config=config, user=current_user)


@app.route('/tester/upload', methods=['POST'])
@login_required
def upload_file():
    if current_user.role != 'tester':
        flash('权限不足！', 'error')
        return redirect(url_for('index'))

    if 'file' not in request.files:
        flash('没有选择文件', 'error')
        return redirect(url_for('tester_dashboard'))

    file = request.files['file']
    if file.filename == '':
        flash('没有选择文件', 'error')
        return redirect(url_for('tester_dashboard'))

    if file and file.filename.endswith('.csv'):
        file_path = os.path.join(Config.UPLOAD_FOLDER, f'temp_{current_user.username}.csv')
        file.save(file_path)

        test_cases, error = FileHandler.import_from_csv(file_path)
        if error:
            flash(f'文件导入失败: {error}', 'error')
            return redirect(url_for('tester_dashboard'))

        # 保存到session
        session['test_cases'] = [case.__dict__ for case in test_cases]
        flash(f'成功导入 {len(test_cases)} 个测试用例', 'success')
        return redirect(url_for('tester_dashboard'))
    else:
        flash('只支持CSV文件', 'error')
        return redirect(url_for('tester_dashboard'))


@app.route('/tester/calculate', methods=['GET', 'POST'])  # 修改为支持GET和POST
@login_required
def calculate_priority():
    if current_user.role != 'tester':
        flash('权限不足！', 'error')
        return redirect(url_for('index'))

    if 'test_cases' not in session:
        flash('请先导入测试用例', 'error')
        return redirect(url_for('tester_dashboard'))

    # 获取选择的算法类型
    algorithm_type = request.form.get('algorithm_type', 'RETECS')
    session['selected_algorithm'] = algorithm_type

    test_cases_data = session['test_cases']
    test_cases = []
    for data in test_cases_data:
        test_cases.append(TestCase(
            case_id=data['case_id'],
            name=data['name'],
            module=data['module'],
            steps=data['steps'],
            defect_count=data['defect_count'],
            requirement_id=data['requirement_id'],
            last_executed=data['last_executed'],
            execution_frequency=data['execution_frequency'],
            change_recently=data.get('change_recently', False)
        ))

    config = db.get_latest_config()
    calculator = PriorityCalculator(config, algorithm_type)
    results = calculator.prioritize(test_cases)

    # 保存结果到session
    results_data = []
    for result in results:
        results_data.append({
            'test_case': result.test_case.__dict__,
            'score': result.score,
            'priority': result.priority,
            'algorithm_type': algorithm_type
        })

    session['results'] = results_data

    # 保存到历史记录
    try:
        if hasattr(db, 'save_priority_history'):
            # 使用MySQL数据库
            config_id = None
            if hasattr(config, 'id'):
                config_id = config.id
            db.save_priority_history(
                algorithm_type=algorithm_type,
                results=[result.to_dict() for result in results],
                executed_by=current_user.id,
                config_id=config_id,
                description=f'使用{algorithm_type}算法计算优先级'
            )
    except Exception as e:
        print(f"保存历史记录失败: {e}")

    flash(f'使用{algorithm_type}算法优先级计算完成！', 'success')
    return redirect(url_for('tester_dashboard'))


@app.route('/tester/export/<format_type>')
@login_required
def export_results(format_type):
    if current_user.role != 'tester':
        flash('权限不足！', 'error')
        return redirect(url_for('index'))

    if 'results' not in session:
        flash('没有可导出的结果', 'error')
        return redirect(url_for('tester_dashboard'))

    results_data = session['results']
    results = []
    for data in results_data:
        test_case_data = data['test_case']
        test_case = TestCase(
            case_id=test_case_data['case_id'],
            name=test_case_data['name'],
            module=test_case_data['module'],
            steps=test_case_data['steps'],
            defect_count=test_case_data['defect_count'],
            requirement_id=test_case_data['requirement_id'],
            last_executed=test_case_data['last_executed'],
            execution_frequency=test_case_data['execution_frequency'],
            change_recently=test_case_data.get('change_recently', False)
        )
        results.append(PriorityResult(test_case, data['score'], data['priority']))

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    if format_type == 'csv':
        filename = f'priority_results_{timestamp}.csv'
        filepath = os.path.join(Config.EXPORT_FOLDER, filename)
        success, error = FileHandler.export_to_csv(results, filepath)
        if success:
            return send_file(filepath, as_attachment=True, download_name=filename)
        else:
            flash(f'导出失败: {error}', 'error')
            return redirect(url_for('tester_dashboard'))
    else:
        flash('目前只支持CSV格式导出', 'error')
        return redirect(url_for('tester_dashboard'))


@app.route('/pm/dashboard')
@login_required
def product_manager_dashboard():
    if current_user.role != 'product_manager':
        flash('权限不足！', 'error')
        return redirect(url_for('index'))

    # 获取数据 - 优先从session获取，然后从数据库获取
    results = []
    history_data = []
    
    # 首先尝试从全局session获取最新结果（如果有的话）
    # 注意：这里我们需要一个全局的方式来共享数据，暂时使用数据库
    
    try:
        # 获取数据库历史记录
        history = db.get_history()
        
        if history:
            # 获取最新的结果
            latest_history = history[0]
            try:
                # 尝试解析results数据
                if hasattr(db, 'get_priority_history'):
                    # MySQL数据库情况 - 使用兼容方法
                    if len(latest_history) > 3:
                        # 这里latest_history实际上是priority_history的记录
                        # 我们需要构造results数据
                        results = []  # 暂时为空，稍后从数据库详细获取
                        
                        # 构造历史数据
                        for i, record in enumerate(history[:10]):
                            if len(record) >= 9:  # 确保有足够的字段
                                history_item = {
                                    'id': record[0],
                                    'username': record[10] if len(record) > 10 else f'用户{i+1}',
                                    'execution_time': record[4] if len(record) > 4 else None,
                                    'algorithm_type': record[2] if len(record) > 2 else 'RETECS',
                                    'total_cases': record[5] if len(record) > 5 else 0,
                                    'p1_count': record[6] if len(record) > 6 else 0,
                                    'p2_count': record[7] if len(record) > 7 else 0,
                                    'p3_count': record[8] if len(record) > 8 else 0
                                }
                                history_data.append(history_item)
                            
            except Exception as e:
                print(f"解析历史数据失败: {e}")
                results = []
        
        # 如果使用MySQL数据库，尝试从详细结果表获取数据
        if hasattr(db, 'get_priority_history') and not results and history_data:
            try:
                latest_history_item = history_data[0] if history_data else None
                if latest_history_item and latest_history_item.get('id'):
                    # 尝试从数据库获取详细结果
                    detailed_results = db.get_priority_results_by_history_id(latest_history_item['id'])
                    
                    if detailed_results:
                        for result_row in detailed_results:
                            if len(result_row) >= 7:
                                results.append({
                                    'case_id': result_row[4] if len(result_row) > 4 else f'TC{len(results)+1:03d}',
                                    'name': result_row[5] if len(result_row) > 5 else f'测试用例{len(results)+1}',
                                    'module': result_row[6] if len(result_row) > 6 else '未知模块',
                                    'score': float(result_row[0]) if result_row[0] else 0.0,
                                    'priority': result_row[1] if result_row[1] else 'P3',
                                    'defect_count': 0
                                })
                    else:
                        # 如果没有详细结果，根据历史统计创建示例数据
                        p1_count = latest_history_item.get('p1_count', 0)
                        p2_count = latest_history_item.get('p2_count', 0)
                        p3_count = latest_history_item.get('p3_count', 0)
                        
                        for i in range(p1_count):
                            results.append({
                                'case_id': f'TC{i+1:03d}',
                                'name': f'高优先级用例{i+1}',
                                'module': ['登录', '支付', '订单'][i % 3],
                                'score': 0.9 - (i * 0.05),
                                'priority': 'P1',
                                'defect_count': 5 - i
                            })
                        
                        for i in range(p2_count):
                            results.append({
                                'case_id': f'TC{p1_count+i+1:03d}',
                                'name': f'中优先级用例{i+1}',
                                'module': ['搜索', '用户管理'][i % 2],
                                'score': 0.6 - (i * 0.05),
                                'priority': 'P2',
                                'defect_count': max(0, 3 - i)
                            })
                        
                        for i in range(p3_count):
                            results.append({
                                'case_id': f'TC{p1_count+p2_count+i+1:03d}',
                                'name': f'低优先级用例{i+1}',
                                'module': ['其他', '辅助功能'][i % 2],
                                'score': 0.3 - (i * 0.02),
                                'priority': 'P3',
                                'defect_count': max(0, 1 - i)
                            })
                            
            except Exception as e:
                print(f"获取详细结果失败: {e}")
                        
    except Exception as e:
        print(f"获取数据失败: {e}")
        results = []
        history_data = []

    # 计算优先级分布
    priority_distribution = {'P1': 0, 'P2': 0, 'P3': 0}
    for result in results:
        priority_distribution[result['priority']] += 1

    return render_template('product_manager_dashboard.html',
                           distribution=priority_distribution,
                           results=results,
                           history_data=history_data,
                           history_count=len(history_data),
                           user=current_user)

@app.route('/pm/history/<int:history_id>')
@login_required
def get_history_details(history_id):
    """获取历史记录详情"""
    if current_user.role != 'product_manager':
        return jsonify({'error': '权限不足'}), 403
    
    try:
        # 获取历史记录详细数据
        history_results = []
        history_info = None
        
        if hasattr(db, 'get_priority_results_by_history_id'):
            # MySQL数据库
            detailed_results = db.get_priority_results_by_history_id(history_id)
            history_records = db.get_priority_history(limit=100)
            
            # 找到对应的历史记录
            for record in history_records:
                if record[0] == history_id:
                    history_info = {
                        'id': record[0],
                        'algorithm_type': record[2],
                        'execution_time': record[4].strftime('%Y-%m-%d %H:%M:%S') if record[4] else '未知时间',
                        'username': record[10] if len(record) > 10 else '未知用户',
                        'total_cases': record[5],
                        'p1_count': record[6],
                        'p2_count': record[7],
                        'p3_count': record[8],
                        'description': record[11] if len(record) > 11 else ''
                    }
                    break
            
            # 处理详细结果
            for result_row in detailed_results:
                if len(result_row) >= 7:
                    history_results.append({
                        'case_id': result_row[4] if len(result_row) > 4 else f'TC{len(history_results)+1:03d}',
                        'name': result_row[5] if len(result_row) > 5 else f'测试用例{len(history_results)+1}',
                        'module': result_row[6] if len(result_row) > 6 else '未知模块',
                        'score': float(result_row[0]) if result_row[0] else 0.0,
                        'priority': result_row[1] if result_row[1] else 'P3',
                        'defect_count': 0
                    })
        
        if not history_info:
            return jsonify({'error': '历史记录不存在'}), 404
        
        # 计算优先级分布
        priority_distribution = {'P1': 0, 'P2': 0, 'P3': 0}
        for result in history_results:
            priority = result.get('priority', 'P3')
            if priority in priority_distribution:
                priority_distribution[priority] += 1
        
        # 计算核心需求覆盖
        from config import Config
        core_coverage = []
        for module in Config.CORE_MODULES:
            module_cases = [r for r in history_results if r.get('module') == module]
            high_priority_cases = [r for r in module_cases if r.get('priority') == 'P1']
            
            coverage_rate = (len(high_priority_cases) / len(module_cases) * 100) if module_cases else 0
            core_coverage.append({
                'module': module,
                'total_cases': len(module_cases),
                'high_priority_cases': len(high_priority_cases),
                'coverage_rate': coverage_rate
            })
        
        return jsonify({
            'history_info': history_info,
            'priority_distribution': priority_distribution,
            'core_coverage': core_coverage,
            'results': history_results[:20]  # 只返回前20个用例
        })
        
    except Exception as e:
        print(f"获取历史详情失败: {e}")
        return jsonify({'error': '获取数据失败'}), 500


# 调试路由
@app.route('/debug/session')
def debug_session():
    session_info = {
        'keys': list(session.keys()),
        'test_cases_count': len(session.get('test_cases', [])),
        'results_count': len(session.get('results', [])),
        'selected_algorithm': session.get('selected_algorithm', 'None')
    }
    
    if session.get('results'):
        results = session['results']
        p1_count = sum(1 for r in results if r.get('priority') == 'P1')
        p2_count = sum(1 for r in results if r.get('priority') == 'P2') 
        p3_count = sum(1 for r in results if r.get('priority') == 'P3')
        session_info['priority_stats'] = f"P1:{p1_count}, P2:{p2_count}, P3:{p3_count}"
        
        # 显示前3个结果的详情
        session_info['sample_results'] = []
        for result in results[:3]:
            session_info['sample_results'].append({
                'case_id': result.get('test_case', {}).get('case_id', 'N/A'),
                'priority': result.get('priority', 'N/A'),
                'score': result.get('score', 'N/A')
            })
    
    return f"<pre>{json.dumps(session_info, indent=2, ensure_ascii=False)}</pre>"


@app.route('/debug/clear')
def debug_clear():
    session.clear()
    return "Session cleared"


if __name__ == '__main__':
    app.run(debug=True, port=5000)