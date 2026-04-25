from flask import Flask, render_template, jsonify
from flask_cors import CORS
import pymysql
from datetime import datetime, date, time, timedelta
import logging
from config import Config

app = Flask(__name__)
CORS(app)
app.config.from_object(Config)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 定义时间常量
MORNING_START = time(9, 0)  # 上午开始时间
LUNCH_START = time(12, 0)  # 午休开始
LUNCH_END = time(13, 30)  # 午休结束
DINNER_START = time(17, 30)  # 晚餐开始
DINNER_END = time(18, 0)  # 晚餐结束
WORK_DAY_STANDARD = 8  # 标准工作日时长（小时）


def calculate_work_minutes(check_in, check_out):
    """
    计算实际工作分钟数（扣除午休和晚餐时间）
    返回：实际工作分钟数
    """
    if not check_in or not check_out:
        return 0

    # 确保 check_in 和 check_out 是 datetime 对象
    if isinstance(check_in, str):
        check_in = datetime.strptime(check_in, '%Y-%m-%d %H:%M:%S')
    if isinstance(check_out, str):
        check_out = datetime.strptime(check_out, '%Y-%m-%d %H:%M:%S')

    if check_in >= check_out:
        return 0

    current = check_in
    total_minutes = 0

    while current < check_out:
        next_minute = current + timedelta(minutes=1)

        current_time = current.time()

        # 检查是否在午休时间（12:00-13:30）
        if LUNCH_START <= current_time < LUNCH_END:
            pass  # 跳过，不计入工时
        # 检查是否在晚餐时间（17:30-18:00）
        elif DINNER_START <= current_time < DINNER_END:
            pass  # 跳过，不计入工时
        else:
            total_minutes += 1

        current = next_minute

    return total_minutes


def get_attendance_status(check_in, check_out, is_workday):
    """
    判断出勤状态
    返回：迟到、早退、未打卡、旷工等状态
    """
    if is_workday != 1:  # 只处理工作日，节假日返回None
        return None

    # 旷工：都没有记录
    if check_in is None and check_out is None:
        return 'absent'

    # 未打卡：只有一条记录（打卡了一次）
    if (check_in is not None and check_out is None) or (check_in is None and check_out is not None):
        return 'miss_check'

    # 有完整的打卡记录
    if check_in and check_out:
        # 检查是否相等（特殊情况的未打卡）
        if check_in == check_out:
            return 'miss_check'

        check_in_time = check_in.time()
        check_out_time = check_out.time()

        late = False
        early = False

        # 迟到判断：出勤时间晚于9:00
        if check_in_time > MORNING_START:
            late = True

        # 早退判断：退勤时间早于17:30
        if check_out_time < DINNER_START:
            early = True

        if late and early:
            return 'late_and_early'
        elif late:
            return 'late'
        elif early:
            return 'early'
        else:
            return 'normal'

    return None


def calculate_overtime_minutes(check_in, check_out):
    """
    计算结余工时（实际工时 - 8小时标准工时）
    返回：结余分钟数（正数为加班，负数为欠班）
    """
    work_minutes = calculate_work_minutes(check_in, check_out)
    standard_minutes = WORK_DAY_STANDARD * 60
    return work_minutes - standard_minutes


def get_db_connection():
    """获取数据库连接"""
    try:
        connection = pymysql.connect(
            host=app.config['DB_HOST'],
            user=app.config['DB_USER'],
            password=app.config['DB_PASSWORD'],
            database=app.config['DB_NAME'],
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        return connection
    except Exception as e:
        logger.error(f"数据库连接失败: {e}")
        return None


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/work_hours_stats')
def get_work_hours_stats():
    """获取员工当月工时统计（含迟到、早退、未打卡、旷工统计）"""
    conn = get_db_connection()
    if not conn:
        return jsonify({
            'success': False,
            'error': '数据库连接失败'
        }), 500

    try:
        cursor = conn.cursor()
        today = date.today()
        month_start = today.replace(day=1)

        # 查询所有工作日类型的出勤记录
        query = """
                SELECT employee_id, \
                       employee_name, \
                       department, \
                       work_date, \
                       check_in_time, \
                       check_out_time, \
                       is_workday
                FROM attendance
                WHERE work_date BETWEEN %s AND %s
                  AND is_workday = 1
                ORDER BY employee_id, work_date \
                """

        cursor.execute(query, (month_start, today))
        records = cursor.fetchall()

        # 按员工分组统计数据
        employee_stats = {}

        for record in records:
            emp_id = record['employee_id']
            emp_name = record['employee_name']
            department = record.get('department', '未分配')
            check_in = record['check_in_time']
            check_out = record['check_out_time']

            if emp_id not in employee_stats:
                employee_stats[emp_id] = {
                    'employee_id': emp_id,
                    'employee_name': emp_name,
                    'department': department,
                    'work_days': 0,
                    'total_work_minutes': 0,
                    'total_overtime_minutes': 0,
                    'late_count': 0,
                    'early_count': 0,
                    'miss_check_count': 0,
                    'absent_count': 0,
                    'normal_count': 0
                }

            stats = employee_stats[emp_id]
            stats['work_days'] += 1

            # 获取出勤状态
            status = get_attendance_status(check_in, check_out, 1)

            # 统计各种状态
            if status == 'late':
                stats['late_count'] += 1
                # 有打卡记录，计算工时
                if check_in and check_out:
                    work_minutes = calculate_work_minutes(check_in, check_out)
                    overtime_minutes = calculate_overtime_minutes(check_in, check_out)
                    stats['total_work_minutes'] += work_minutes
                    stats['total_overtime_minutes'] += overtime_minutes

            elif status == 'early':
                stats['early_count'] += 1
                if check_in and check_out:
                    work_minutes = calculate_work_minutes(check_in, check_out)
                    overtime_minutes = calculate_overtime_minutes(check_in, check_out)
                    stats['total_work_minutes'] += work_minutes
                    stats['total_overtime_minutes'] += overtime_minutes

            elif status == 'late_and_early':
                stats['late_count'] += 1
                stats['early_count'] += 1
                if check_in and check_out:
                    work_minutes = calculate_work_minutes(check_in, check_out)
                    overtime_minutes = calculate_overtime_minutes(check_in, check_out)
                    stats['total_work_minutes'] += work_minutes
                    stats['total_overtime_minutes'] += overtime_minutes

            elif status == 'normal':
                stats['normal_count'] += 1
                if check_in and check_out:
                    work_minutes = calculate_work_minutes(check_in, check_out)
                    overtime_minutes = calculate_overtime_minutes(check_in, check_out)
                    stats['total_work_minutes'] += work_minutes
                    stats['total_overtime_minutes'] += overtime_minutes

            elif status == 'miss_check':
                stats['miss_check_count'] += 1
                # 未打卡不计算工时

            elif status == 'absent':
                stats['absent_count'] += 1
                # 旷工不计算工时

        # 计算公司整体统计
        total_late = sum(s['late_count'] for s in employee_stats.values())
        total_early = sum(s['early_count'] for s in employee_stats.values())
        total_miss = sum(s['miss_check_count'] for s in employee_stats.values())
        total_absent = sum(s['absent_count'] for s in employee_stats.values())
        total_overtime_minutes = sum(s['total_overtime_minutes'] for s in employee_stats.values())

        # 格式化返回数据
        stats_list = []
        for emp_id, stats in employee_stats.items():
            # 计算平均工时（小时）
            avg_hours = round(stats['total_work_minutes'] / 60 / stats['work_days'], 1) if stats['work_days'] > 0 else 0
            # 总结余工时（小时）
            total_overtime_hours = round(stats['total_overtime_minutes'] / 60, 1)

            stats_list.append({
                'employee_id': stats['employee_id'],
                'employee_name': stats['employee_name'],
                'department': stats['department'],
                'avg_hours': avg_hours,
                'work_days': stats['work_days'],
                'total_overtime_hours': total_overtime_hours,
                'late_count': stats['late_count'],
                'early_count': stats['early_count'],
                'miss_check_count': stats['miss_check_count'],
                'absent_count': stats['absent_count']
            })

        # 按平均工时从高到低排序
        stats_list.sort(key=lambda x: x['avg_hours'], reverse=True)

        # 计算公司平均工时
        company_avg_hours = round(sum(s['avg_hours'] for s in stats_list) / len(stats_list), 1) if stats_list else 0

        return jsonify({
            'success': True,
            'data': stats_list,
            'company_stats': {
                'company_avg_hours': company_avg_hours,
                'total_employees': len(stats_list)
            },
            'summary': {
                'total_late_count': total_late,
                'total_early_count': total_early,
                'total_miss_count': total_miss,
                'total_absent_count': total_absent,
                'total_overtime_hours': round(total_overtime_minutes / 60, 1)
            },
            'stat_date': today.strftime('%Y-%m-%d'),
            'month': today.strftime('%Y年%m月')
        })

    except Exception as e:
        logger.error(f"查询失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        cursor.close()
        conn.close()


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)