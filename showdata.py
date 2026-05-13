import pymysql
from contextlib import contextmanager

db_config = {
    'host': '127.0.0.1',
    'user': 'root',
    'password': '123456',
    'database': 'mydata',
    'charset':'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor  # 返回字典形式的结果
}

@contextmanager
def connect_db():
    try:
        db = pymysql.connect(**db_config)  # 连接数据库
        yield db  # 得到数据库连接对象
        db.close()  # 关闭数据库连接
    except Exception as e:
        print(e)  # 输出错误信息


def get_admin_user(username,password):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "select id,password from admin where username=%s"
            cursor.execute(sql, (username,))  # 执行sql语句，并传入参数
            result = cursor.fetchone()  # 获取查询结果
            return result  # 返回查询结果

def get_name(name):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "SELECT * FROM users WHERE name=%s"  # 定义sql语句
            cursor.execute(sql, (name,))  # 执行sql语句，并传入参数
            result = cursor.fetchone()  # 获取查询结果
            if result is not None:
                return name  # 返回查询结果

def get_usersname_secret(name):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "SELECT passwd FROM users WHERE name=%s"  # 定义sql语句
            cursor.execute(sql, (name,))  # 执行sql语句，并传入参数
            result = cursor.fetchone()  # 获取查询结果
            return result  # 返回查询结果   

def get_mibao_question(name):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "SELECT question FROM users WHERE name=%s"  # 定义sql语句
            cursor.execute(sql, (name,))  # 执行sql语句，并传入参数
            result = cursor.fetchone()  # 获取查询结果
            return result  # 返回查询结果

def get_mibao_answer(name,answer):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "SELECT * FROM users WHERE name=%s AND answer=%s"  # 定义sql语句
            cursor.execute(sql, (name,answer))  # 执行sql语句，并传入参数
            result = cursor.fetchone()  # 获取查询结果
            return result  # 返回查询结果
        
def insert_students(name, passwd, question, answer,avatar, display_name):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "INSERT INTO users (name, passwd, question, answer,avatar, display_name) VALUES (%s, %s,%s, %s, %s,%s)"  # 定义sql语句
            cursor.execute(sql, (name, passwd, question, answer,avatar, display_name))  # 执行sql语句，并传入参数
            db.commit()  # 提交事务
            return True  # 返回True表示插入成功
        
def update_students(user_id, name, passwd,avatar, display_name):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "UPDATE users SET name=%s, passwd=%s,avatar=%s, display_name=%s WHERE id=%s"  # 定义sql语句
            cursor.execute(sql, (name, passwd,avatar, display_name,user_id))  # 执行sql语句，并传入参数
            db.commit()  # 提交事务
            affected_rows = cursor.rowcount  # 获取影响的行数
            if affected_rows == 0:  # 如果影响的行数为0，表示没有更新成功
                return False  # 返回False表示更新失败
            return True  # 返回True表示更新成功
        
def delete_students(id):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "DELETE FROM users WHERE id=%s"  # 定义sql语句
            cursor.execute(sql, (id,))  # 执行sql语句，并传入参数
            db.commit()  # 提交事务
            return True  # 返回True表示删除成功


def load_users(id):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "SELECT * FROM users WHERE id=%s"  # 定义sql语句
            cursor.execute(sql, (id,))  # 执行sql语句，并传入参数
            result = cursor.fetchone()  # 获取查询结果
            return result  # 返回查询结果
        
def create_conversation(user_id,title):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "insert into conversations (user_id,title) values (%s,%s)"
            cursor.execute(sql, (user_id,title))  # 执行sql语句，并传入参数
            db.commit()  # 提交事务
            return cursor.lastrowid  # 返回最后插入的id

def get_conversations(user_id):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "select * from conversations where user_id=%s order by " \
            "created_at desc"
            cursor.execute(sql, (user_id,))  # 执行sql语句，并传入参数
            return cursor.fetchall()  # 获取查询结果

def get_messages(conversation_id):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "select * from messages where conversation_id=%s order by " \
            "created_at asc"
            cursor.execute(sql, (conversation_id,))  # 执行sql语句，并传入参数
            return cursor.fetchall()  # 获取查询结果
        
#获取部分历史会话信息
def get_conversation_history(conversation_id):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "select sender,content from messages where conversation_id = %s " \
            "order by created_at asc"
            cursor.execute(sql, (conversation_id,))  # 执行sql语句，并传入参数
            result = cursor.fetchall()  # 获取查询结果
    
    history = []
    for row in result:
        role = "user" if row['sender'] == "user" else "bot"
        history.append({
            "role":role,
            "content":row['content']
        })
    return history


#获取所有信息
def get_all_messages():
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = """
                select m.id,m.content,m.sender,m.created_at,c.user_id
                from messages m
                join conversations c on m.conversation_id=c.id
                order by m.created_at DESC
            """
            cursor.execute(sql)  # 执行sql语句，并传入参数
            return cursor.fetchall()  # 获取查询结果
#删除指定信息
def delete_message(msg_id):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "delete from messages where id=%s"
            cursor.execute(sql, (msg_id,))  # 执行sql语句，并传入参数
            db.commit()  # 提交事务


def save_message(conversation_id,content,sender):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "insert into messages (conversation_id,content,sender) " \
            "values (%s,%s,%s)"
            cursor.execute(sql, (conversation_id,content,sender))  # 执行sql语句，并传入参数
            db.commit()  # 提交事务
            return cursor.lastrowid  # 返回最后插入的id

def update_conversation_title(conversation_id,title):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            sql = "update conversations set title=%s where id=%s"
            cursor.execute(sql, (title,conversation_id))  # 执行sql语句，并传入参数
            db.commit()  # 提交事务

def delete_conversation(conversation_id):
    with connect_db() as db:  # 连接数据库
        with db.cursor() as cursor:  # 获取游标
            cursor.execute("delete from messages where conversation_id=%s",
                           (conversation_id,))  # 执行sql语句，并传入参数
            sql = "delete from conversations where id=%s"
            cursor.execute(sql, (conversation_id,))  # 执行sql语句，并传入参数
            db.commit()  # 提交事务