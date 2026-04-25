# 员工工时统计系统部署文档

## 一、系统概述

本系统用于统计员工当月工时数据，包括平均工时、工时结余、迟到、早退、未打卡、旷工等考勤指标，并按平均工时从高到低排序展示。

### 主要功能
- 📊 员工工时排行榜（按平均工时排序）
- ⏱️ 工时结余计算（实际工时 - 8小时标准工时）
- ⚠️ 考勤异常统计（迟到、早退、未打卡、旷工）
- 📢 公告栏展示
- 🔄 数据自动刷新（每5分钟）

---

## 二、环境要求
```bash
# 系统要求
- Ubuntu 20.04/22.04 或 CentOS 7/8
- Python 3.8+
- MySQL 5.7+ / MariaDB 10.3+
- Apache2 2.4+
- pip3
```

## 三、快速部署（使用 Apache2 + mod_wsgi）
### 3.1安装必要软件
```bash
# Ubuntu/Debian 系统
sudo apt update
sudo apt install -y apache2 libapache2-mod-wsgi-py3 mysql-server python3-pip python3-venv

# CentOS/RHEL 系统
sudo yum install -y httpd mod_wsgi mariadb-server python3-pip
```

### 3.2 创建项目目录
```bash
# 创建项目目录
sudo mkdir -p /var/www/attendance_system
sudo mkdir -p /var/www/attendance_system/logs
sudo mkdir -p /var/www/attendance_system/templates

# 设置权限
sudo chown -R www-data:www-data /var/www/attendance_system  # Ubuntu
# sudo chown -R apache:apache /var/www/attendance_system    # CentOS
```

### 3.3 上传代码文件
将以下文件上传到 /var/www/attendance_system/：
```text
attendance_system/
├── app.py              # 主应用
├── config.py           # 配置文件
├── requirements.txt    # 依赖包
├── attendance.wsgi     # WSGI 入口文件
└── templates/
    └── index.html      # 前端页面
```

### 3.4 创建 WSGI 入口文件
```bash
#!/usr/bin/python3
import sys
import logging

# 设置项目路径
sys.path.insert(0, '/var/www/attendance_system')

# 配置日志
logging.basicConfig(stream=sys.stderr, level=logging.INFO)

# 导入应用
from app import app as application
```

### 3.5 安装 Python 依赖
```bash
cd /var/www/attendance_system

# 创建虚拟环境（可选但推荐）
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 退出虚拟环境
deactivate
```


### 3.6 配置 Apache2
创建配置文件：/etc/apache2/sites-available/attendance.conf
```apache
<VirtualHost *:80>
    ServerName your-domain.com
    ServerAdmin admin@your-domain.com
    
    # 项目目录
    DocumentRoot /var/www/attendance_system
    
    # WSGI 配置
    WSGIDaemonProcess attendance user=www-data group=www-data threads=5 python-home=/var/www/attendance_system/venv
    WSGIScriptAlias / /var/www/attendance_system/attendance.wsgi
    
    <Directory /var/www/attendance_system>
        WSGIProcessGroup attendance
        WSGIApplicationGroup %{GLOBAL}
        Require all granted
    </Directory>
    
    # 静态文件
    Alias /static /var/www/attendance_system/static
    <Directory /var/www/attendance_system/static>
        Require all granted
    </Directory>
    
    # 日志
    ErrorLog ${APACHE_LOG_DIR}/attendance_error.log
    CustomLog ${APACHE_LOG_DIR}/attendance_access.log combined
    
    # 设置环境变量
    SetEnv DB_HOST "localhost"
    SetEnv DB_USER "attendance_user"
    SetEnv DB_PASSWORD "your_password"
    SetEnv DB_NAME "attendance_db"
</VirtualHost>
```

### 3.7 启用站点并重启 Apache
```bash
# Ubuntu/Debian
sudo a2enmod wsgi
sudo a2ensite attendance.conf
sudo a2dissite 000-default.conf
sudo systemctl restart apache2

# CentOS/RHEL
sudo systemctl enable httpd
sudo systemctl restart httpd
```

## 3.8 配置防火墙
```bash
# Ubuntu
sudo ufw allow 80/tcp
sudo ufw reload

# CentOS
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --reload
```

## 四、数据库配置
### 4.1 创建数据库和用户
```sql
-- 登录 MySQL
mysql -u root -p

-- 创建数据库
CREATE DATABASE IF NOT EXISTS attendance_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 创建用户
CREATE USER 'attendance_user'@'localhost' IDENTIFIED BY 'your_secure_password';

-- 授权
GRANT ALL PRIVILEGES ON attendance_db.* TO 'attendance_user'@'localhost';
FLUSH PRIVILEGES;
```

### 4.2 创建数据表
```sql
USE attendance_db;

CREATE TABLE IF NOT EXISTS attendance (
    id INT PRIMARY KEY AUTO_INCREMENT,
    employee_id VARCHAR(20) NOT NULL COMMENT '工号',
    employee_name VARCHAR(50) NOT NULL COMMENT '姓名',
    department VARCHAR(50) DEFAULT '未分配' COMMENT '部门',
    work_date DATE NOT NULL COMMENT '日期',
    check_in_time DATETIME COMMENT '上班时间',
    check_out_time DATETIME COMMENT '下班时间',
    is_workday TINYINT DEFAULT 1 COMMENT '1:工作日 2:节假日',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_employee (employee_id),
    INDEX idx_date (work_date),
    INDEX idx_employee_date (employee_id, work_date),
    UNIQUE KEY uk_employee_date (employee_id, work_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='员工出勤记录表';
```

## 五、构建测试数据
### 5.1 基础测试数据（5个员工，一周数据）
```sql
-- 插入员工测试数据（2026年4月1日-7日）

-- 员工1：张三（技术部）- 正常出勤
INSERT INTO attendance (employee_id, employee_name, department, work_date, check_in_time, check_out_time, is_workday) VALUES
('E001', '张三', '技术部', '2026-04-01', '2026-04-01 09:00:00', '2026-04-01 18:00:00', 1),
('E001', '张三', '技术部', '2026-04-02', '2026-04-02 09:00:00', '2026-04-02 18:30:00', 1),
('E001', '张三', '技术部', '2026-04-03', '2026-04-03 08:55:00', '2026-04-03 19:00:00', 1),
('E001', '张三', '技术部', '2026-04-06', '2026-04-06 09:00:00', '2026-04-06 18:00:00', 1),
('E001', '张三', '技术部', '2026-04-07', '2026-04-07 09:00:00', '2026-04-07 18:00:00', 1);

-- 员工2：李四（市场部）- 有迟到和早退
INSERT INTO attendance (employee_id, employee_name, department, work_date, check_in_time, check_out_time, is_workday) VALUES
('E002', '李四', '市场部', '2026-04-01', '2026-04-01 09:15:00', '2026-04-01 18:00:00', 1),  -- 迟到
('E002', '李四', '市场部', '2026-04-02', '2026-04-02 09:00:00', '2026-04-02 17:00:00', 1),  -- 早退
('E002', '李四', '市场部', '2026-04-03', '2026-04-03 09:30:00', '2026-04-03 16:30:00', 1),  -- 迟到+早退
('E002', '李四', '市场部', '2026-04-06', '2026-04-06 09:00:00', '2026-04-06 18:00:00', 1),
('E002', '李四', '市场部', '2026-04-07', '2026-04-07 09:10:00', '2026-04-07 18:00:00', 1);  -- 迟到

-- 员工3：王五（技术部）- 有未打卡和旷工
INSERT INTO attendance (employee_id, employee_name, department, work_date, check_in_time, check_out_time, is_workday) VALUES
('E003', '王五', '技术部', '2026-04-01', '2026-04-01 09:00:00', NULL, 1),  -- 未打卡
('E003', '王五', '技术部', '2026-04-02', NULL, NULL, 1),  -- 旷工
('E003', '王五', '技术部', '2026-04-03', '2026-04-03 09:00:00', '2026-04-03 18:00:00', 1),
('E003', '王五', '技术部', '2026-04-06', '2026-04-06 10:00:00', '2026-04-06 19:00:00', 1);  -- 迟到+加班

-- 员工4：赵六（人事部）- 全勤打卡
INSERT INTO attendance (employee_id, employee_name, department, work_date, check_in_time, check_out_time, is_workday) VALUES
('E004', '赵六', '人事部', '2026-04-01', '2026-04-01 08:50:00', '2026-04-01 18:10:00', 1),
('E004', '赵六', '人事部', '2026-04-02', '2026-04-02 08:55:00', '2026-04-02 18:05:00', 1),
('E004', '赵六', '人事部', '2026-04-03', '2026-04-03 08:45:00', '2026-04-03 19:30:00', 1),  -- 加班
('E004', '赵六', '人事部', '2026-04-06', '2026-04-06 08:50:00', '2026-04-06 18:00:00', 1),
('E004', '赵六', '人事部', '2026-04-07', '2026-04-07 08:55:00', '2026-04-07 18:15:00', 1);

-- 员工5：孙七（财务部）- 节假日数据测试
INSERT INTO attendance (employee_id, employee_name, department, work_date, check_in_time, check_out_time, is_workday) VALUES
('E005', '孙七', '财务部', '2026-04-01', '2026-04-01 09:00:00', '2026-04-01 17:00:00', 1),  -- 早退
('E005', '孙七', '财务部', '2026-04-02', '2026-04-02 09:00:00', '2026-04-02 18:00:00', 1),
('E005', '孙七', '财务部', '2026-04-04', '2026-04-04 10:00:00', '2026-04-04 15:00:00', 2),  -- 节假日，不计入统计
('E005', '孙七', '财务部', '2026-04-05', '2026-04-05 09:00:00', '2026-04-05 18:00:00', 2),  -- 节假日，不计入统计
('E005', '孙七', '财务部', '2026-04-06', '2026-04-06 09:00:00', '2026-04-06 18:00:00', 1);
```

### 5.2 批量生成测试数据（30天，10个员工）
```sql
-- 创建存储过程批量生成测试数据
DELIMITER $$

CREATE PROCEDURE generate_test_data()
BEGIN
    DECLARE i INT DEFAULT 1;
    DECLARE j INT DEFAULT 1;
    DECLARE emp_id VARCHAR(20);
    DECLARE emp_name VARCHAR(50);
    DECLARE emp_dept VARCHAR(50);
    DECLARE test_date DATE;
    DECLARE check_in TIME;
    DECLARE check_out TIME;
    DECLARE rand_val INT;
    
    -- 员工基础数据
    WHILE j <= 10 DO
        SET emp_id = CONCAT('E', LPAD(j, 3, '0'));
        SET emp_name = CONCAT('员工', j);
        SET emp_dept = ELT(1 + FLOOR(RAND() * 4), '技术部', '市场部', '人事部', '财务部');
        
        -- 生成4月的数据
        SET i = 1;
        WHILE i <= 30 DO
            SET test_date = CONCAT('2026-04-', LPAD(i, 2, '0'));
            
            -- 随机生成打卡时间（工作日正常打卡，周末随机）
            IF DAYOFWEEK(test_date) NOT IN (1, 7) THEN  -- 1=周日, 7=周六
                SET rand_val = FLOOR(RAND() * 10);
                
                IF rand_val < 7 THEN  -- 70% 正常打卡
                    SET check_in = ADDTIME('09:00:00', SEC_TO_TIME(FLOOR(RAND() * 1800)));  -- 9:00 ± 30分钟
                    SET check_out = ADDTIME('18:00:00', SEC_TO_TIME(FLOOR(RAND() * 3600))); -- 18:00 ± 60分钟
                    INSERT INTO attendance (employee_id, employee_name, department, work_date, check_in_time, check_out_time, is_workday)
                    VALUES (emp_id, emp_name, emp_dept, test_date, 
                            CONCAT(test_date, ' ', check_in),
                            CONCAT(test_date, ' ', check_out), 1);
                ELSEIF rand_val = 7 THEN  -- 10% 迟到
                    SET check_in = ADDTIME('09:15:00', SEC_TO_TIME(FLOOR(RAND() * 1800)));
                    SET check_out = ADDTIME('18:00:00', SEC_TO_TIME(FLOOR(RAND() * 3600)));
                    INSERT INTO attendance (employee_id, employee_name, department, work_date, check_in_time, check_out_time, is_workday)
                    VALUES (emp_id, emp_name, emp_dept, test_date,
                            CONCAT(test_date, ' ', check_in),
                            CONCAT(test_date, ' ', check_out), 1);
                ELSEIF rand_val = 8 THEN  -- 10% 早退
                    SET check_in = ADDTIME('08:30:00', SEC_TO_TIME(FLOOR(RAND() * 1800)));
                    SET check_out = ADDTIME('16:30:00', SEC_TO_TIME(FLOOR(RAND() * 1800)));
                    INSERT INTO attendance (employee_id, employee_name, department, work_date, check_in_time, check_out_time, is_workday)
                    VALUES (emp_id, emp_name, emp_dept, test_date,
                            CONCAT(test_date, ' ', check_in),
                            CONCAT(test_date, ' ', check_out), 1);
                ELSE  -- 10% 异常（未打卡或旷工）
                    IF RAND() > 0.5 THEN
                        -- 未打卡（只有上班卡）
                        INSERT INTO attendance (employee_id, employee_name, department, work_date, check_in_time, check_out_time, is_workday)
                        VALUES (emp_id, emp_name, emp_dept, test_date,
                                CONCAT(test_date, ' 09:00:00'), NULL, 1);
                    ELSE
                        -- 旷工（无打卡记录）不插入
                        -- 跳过
                    END IF;
                END IF;
            ELSE
                -- 周末插入节假日记录
                SET rand_val = FLOOR(RAND() * 2);
                IF rand_val = 0 THEN
                    INSERT INTO attendance (employee_id, employee_name, department, work_date, check_in_time, check_out_time, is_workday)
                    VALUES (emp_id, emp_name, emp_dept, test_date, NULL, NULL, 2);
                END IF;
            END IF;
            
            SET i = i + 1;
        END WHILE;
        
        SET j = j + 1;
    END WHILE;
END$$

DELIMITER ;

-- 执行存储过程生成数据
CALL generate_test_data();

-- 删除存储过程（可选）
DROP PROCEDURE generate_test_data;
```

### 5.3 验证数据
```sql
-- 查看数据总量
SELECT COUNT(*) as total_records FROM attendance;

-- 查看各员工统计
SELECT 
    employee_id,
    employee_name,
    department,
    COUNT(*) as days,
    SUM(CASE WHEN is_workday = 1 THEN 1 ELSE 0 END) as workdays,
    SUM(CASE WHEN is_workday = 2 THEN 1 ELSE 0 END) as holidays
FROM attendance
GROUP BY employee_id, employee_name, department;

-- 查看考勤异常统计
SELECT 
    employee_name,
    SUM(CASE WHEN TIME(check_in_time) > '09:00:00' AND is_workday = 1 THEN 1 ELSE 0 END) as late_count,
    SUM(CASE WHEN TIME(check_out_time) < '17:30:00' AND check_out_time IS NOT NULL AND is_workday = 1 THEN 1 ELSE 0 END) as early_count,
    SUM(CASE WHEN (check_in_time IS NULL AND check_out_time IS NOT NULL) OR (check_in_time IS NOT NULL AND check_out_time IS NULL) THEN 1 ELSE 0 END) as miss_count,
    SUM(CASE WHEN check_in_time IS NULL AND check_out_time IS NULL AND is_workday = 1 THEN 1 ELSE 0 END) as absent_count
FROM attendance
WHERE work_date BETWEEN '2026-04-01' AND '2026-04-30'
GROUP BY employee_name;
```

## 六、配置应用程序
### 6.1 修改配置文件
文件：/var/www/attendance_system/config.py
```python
import os

class Config:
    # 数据库配置
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_USER = os.environ.get('DB_USER', 'attendance_user')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'your_secure_password')
    DB_NAME = os.environ.get('DB_NAME', 'attendance_db')
    
    # Flask配置
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-here-change-in-production')
    DEBUG = False
    
    # 其他配置
    JSON_AS_ASCII = False
```

### 6.2 依赖文件
文件：/var/www/attendance_system/requirements.txt
```text
Flask==2.3.3
flask-cors==4.0.0
PyMySQL==1.1.0
```

## 七、测试方法
### 7.1 本地测试（开发环境）
```bash
# 1. 进入项目目录
cd /var/www/attendance_system

# 2. 安装依赖
pip3 install -r requirements.txt

# 3. 修改 config.py 中的数据库配置

# 4. 直接运行 Flask 应用
python3 app.py

# 5. 访问测试
curl http://localhost:5000/api/work_hours_stats
```

### 7.2 Web 访问测试
```bash
# 1. 本地访问
http://localhost:5000

# 2. 远程访问
http://your-server-ip

# 3. API 接口测试
curl http://your-server-ip/api/work_hours_stats
```

### 7.3 性能测试
```bash
# 使用 ab 进行压力测试
ab -n 1000 -c 10 http://localhost:5000/api/work_hours_stats

# 预期结果
# Requests per second: > 50
# Time per request: < 200ms
```

## 八、故障排查
### 8.1 查看日志
```bash
# Apache 错误日志
sudo tail -f /var/log/apache2/attendance_error.log

# Apache 访问日志
sudo tail -f /var/log/apache2/attendance_access.log

# 应用日志
sudo tail -f /var/www/attendance_system/logs/app.log
```

### 8.2 常见问题
#### 问题1：500 Internal Server Error
```bash
# 检查 WSGI 配置
sudo apache2ctl configtest

# 检查 Python 依赖
cd /var/www/attendance_system
source venv/bin/activate
python -c "import flask, pymysql, flask_cors"
deactivate

# 检查文件权限
sudo chmod 755 /var/www/attendance_system
sudo chmod 644 /var/www/attendance_system/app.py****
```

#### 问题2：数据库连接失败
```bash
# 测试数据库连接
mysql -u attendance_user -p -h localhost -e "SELECT 1"

# 检查配置文件
cat /var/www/attendance_system/config.py

# 重启 MySQL
sudo systemctl restart mysql
```

#### 问题3：页面无法访问
```bash
# 检查 Apache 是否运行
sudo systemctl status apache2

# 检查端口是否监听
sudo netstat -tlnp | grep :80

# 检查防火墙
sudo ufw status
```

#### 问题4：mod_wsgi 未安装
```bash
# Ubuntu
sudo apt-get install libapache2-mod-wsgi-py3
sudo a2enmod wsgi
sudo systemctl restart apache2

# CentOS
sudo yum install mod_wsgi
sudo systemctl restart httpd
```

## 九、维护命令
### 9.1 服务管理
```bash
# 重启 Apache
sudo systemctl restart apache2

# 查看 Apache 状态
sudo systemctl status apache2

# 重启 MySQL
sudo systemctl restart mysql
```

### 9.2 数据库备份
```bash
# 备份数据库
mysqldump -u root -p attendance_db > backup_$(date +%Y%m%d).sql

# 备份程序文件
tar -czf attendance_backup_$(date +%Y%m%d).tar.gz /var/www/attendance_system
```

### 日志清理（设置定时任务）
```bash
# 编辑 crontab
sudo crontab -e

# 添加日志清理任务（每天凌晨2点清理30天前的日志）
0 2 * * * find /var/log/apache2/ -name "*.log" -mtime +30 -delete
0 2 * * * find /var/www/attendance_system/logs/ -name "*.log" -mtime +30 -delete
```

## 十、安全建议
### 1. 修改默认密码，使用强密码策略。
```python
# config.py 中的 SECRET_KEY 使用强随机字符串
import secrets
SECRET_KEY = secrets.token_hex(32)
```

### 2. 限制 API 访问频率（可选）
```python
# 添加 rate limiting
from flask_limiter import Limiter
```

## 十一、访问地址
- 员工访问地址：http://your-server-ip/
- API 接口：http://your-server-ip/api/work_hours_stats


## 附录：快速启动脚本
创建快速部署脚本：deploy.sh
```bash
#!/bin/bash

# 快速部署脚本
echo "开始部署员工工时统计系统..."

# 1. 创建目录
sudo mkdir -p /var/www/attendance_system
sudo mkdir -p /var/www/attendance_system/templates
sudo mkdir -p /var/www/attendance_system/logs

# 2. 复制文件（需要先准备好文件）
# cp app.py config.py requirements.txt attendance.wsgi /var/www/attendance_system/
# cp templates/index.html /var/www/attendance_system/templates/

# 3. 安装依赖
cd /var/www/attendance_system
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
deactivate

# 4. 配置 Apache
sudo a2enmod wsgi
sudo cp attendance.conf /etc/apache2/sites-available/
sudo a2ensite attendance.conf
sudo a2dissite 000-default.conf

# 5. 重启服务
sudo systemctl restart apache2

echo "部署完成！访问 http://$(hostname -I | awk '{print $1}') 查看"
```