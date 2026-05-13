from flask import Flask, request,session, redirect,url_for,render_template,flash,jsonify
import requests
import pymysql
import showdata
from flask_login import LoginManager,UserMixin,login_user,login_required,logout_user,current_user
import os
from werkzeug.utils import secure_filename
from contextlib import contextmanager
from datetime import datetime
from transformers import AutoModel,AutoTokenizer
import torch
from openai import OpenAI



app = Flask(__name__)
app.secret_key = 'secret_key'

app.config['UPLOAD_FOLDER'] = 'e:\program_file\Webcode\Webcode\static\image'
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])


#####################上传图片的限制格式############################
ALLOWED_EXTENSIONS = set(['png', 'jpg', 'jpeg', 'gif','webp'])

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1] in ALLOWED_EXTENSIONS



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




#####################login#########################
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'  #设置登录路由

#加载用户
class User(UserMixin):
    def __init__(self,user_id,name,passwd,question,answer,avatar,display_name):
        self.id = user_id
        self.name = name
        self.passwd = passwd
        self.question = question
        self.answer = answer
        self.avatar = avatar
        self.display_name = display_name

@login_manager.user_loader
def load_user(user_id):
    user_data = showdata.load_users(user_id)
    if user_data:
        return User(
            user_id=user_data['id'],
            name=user_data['name'],
            passwd=user_data['passwd'],
            question=user_data['question'],
            answer=user_data['answer'],
            avatar=user_data['avatar'],
            display_name=user_data['display_name']
        )
    return None


def validate_login(username, password): 
    connection = pymysql.connect(**db_config)
    try:
        with connection.cursor() as cursor:
            sql = "SELECT * FROM users WHERE name=%s AND passwd=%s"
            cursor.execute(sql, (username, password))
            user_data = cursor.fetchone()
            return user_data
    finally:
        connection.close()

#####################登录############################

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        remember = True if request.form.get('remember') else False
        user_data = validate_login(username, password)
        if user_data:
            user = User(
                user_id=user_data['id'],
                name=user_data['name'],
                passwd=user_data['passwd'],
                question=user_data['question'],
                answer=user_data['answer'],
                avatar=user_data['avatar'],
                display_name=user_data['display_name']
            )
            flash('Login success')
            login_user(user,remember=remember)
            return redirect(url_for('home'))
        else:
            flash('Invalid username or password')
            return render_template('login-new.html')
    return render_template('login-new.html')

########################管理员登录####################
@app.route('/adminlogin', methods=['GET','POST'])
def adminlogin():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        result = showdata.get_admin_user(username,password)
        if result and password == result['password']:
            return redirect(url_for('mysql'))
        else:
            flash('用户名或密码错误','error')
    return render_template('adminlogin.html')
########################登出##########################

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('welcome'))


########################获取当前用户#################
        
@app.route('/get_current_user')
@login_required
def get_current_user():
    user_data = {
        'id': current_user.id,
        'name': current_user.name,
        'passwd': current_user.passwd,
        'question': current_user.question,
        'answer': current_user.answer,
        'avatar': current_user.avatar,
        'display_name': current_user.display_name
    }
    return jsonify({
        'code':0,
        'msg':'获取成功',
        'data':user_data
    })

#####################更改昵称#######################
@app.route('/update_display_name', methods=['POST'])
@login_required
def update_display_name():
    new_display_name = request.json.get('new_display_name')
    if not new_display_name:
        return jsonify({'code': 1, 'msg': '昵称不能为空'})
    try:
        showdata.update_students(
            current_user.id,
            current_user.name,
            current_user.passwd,
            current_user.avatar,
            new_display_name)
        return jsonify({'code': 0, 'msg': '昵称修改成功'})
    except Exception as e:
        return jsonify({'code': 2, 'msg': f'昵称修改失败:{str(e)}'})
    

#####################首页###########################
@app.route('/')
def welcome():
    return render_template('welcome.html')


#####################注册###########################
@app.route('/signup', methods=['POST'])
def signup():
    data = request.get_json()  
    username = data.get('username')  
    password = data.get('password')  
    question = data.get('question')  
    answer = data.get('answer')  
    display_name = data.get('display_name')  
    avatar = data.get('avatar','/static/image/default_avatar.png')  

    # 注册失败  
    if showdata.get_name(username):  
        return jsonify({'code': 1, 'msg': '用户名已存在'})
    else:  
        # 注册成功  
        if showdata.insert_students(username, password, question, answer, avatar, display_name):  
            return jsonify({'code': 0, 'msg': '注册成功'})
        else:  
            return jsonify({'code': 2, 'msg': '注册失败'})
    

@app.route('/register')
def register():
    return render_template('register-new.html')

#######################密保###########################
@app.route('/secretback')
def secretback():
    return render_template('secret2.html')

@app.route('/secret',methods=['GET','POST'])
def secret():
    return render_template('secret.html')

@app.route('/getsecret',methods=['GET','POST'])
def getsecret():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        # 检查用户名是否存在
        if not showdata.get_name(username):
            return jsonify({'code': 1, 'msg': '用户名不正确或不存在'})
            
        # 获取密保问题
        else:
            mibao_question = showdata.get_mibao_question(username)
            passwd = showdata.get_usersname_secret(username)
            return jsonify({
                'code': 0, 
                'msg': '验证成功',
                'passwd': passwd, 
                'username':username,
                'mibao_question': mibao_question})

#######################密保答案验证###########################
@app.route('/return_secret',methods=['POST'])
def return_secret():
    data = request.get_json()
    name = data.get('username')
    answer = data.get('mibao_answer')
    if showdata.get_mibao_answer(name,answer):
        return jsonify({'code': 0, 'msg': '验证成功'})
    else:
        return jsonify({'code': 1, 'msg': '验证失败'})

#######################聊天界面###############################
@app.route('/home')
@login_required
def home():
    return render_template('chat.html',user=current_user)


#######################用户信息###########################
@app.route('/api/conversations',methods=['GET'])
@login_required
def conversations():
    conversations = showdata.get_conversations(current_user.id)
    return jsonify({'code': 0,'data': conversations})

#########################会话创建#############################
@app.route('/api/conversation',methods=['POST'])
@login_required
def create_conversation():
    conv_id = showdata.create_conversation(current_user.id,"新对话")
    return jsonify({
        'code': 0,
        'data':{
            'id':conv_id,
            'title':"新对话",
            'created_at':datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    })

#########################会话名称修改#############################
@app.route('/api/conversation/<int:conv_id>/title',methods=['PUT'])
@login_required
def update_conversation_title(conv_id):
    new_title = request.json.get('title')
    showdata.update_conversation_title(conv_id,new_title)
    return jsonify({'code':0})


#########################会话删除#############################
@app.route('/api/conversation/<int:conv_id>',methods=['DELETE'])
@login_required
def delete_conversation(conv_id):
    try:
        showdata.delete_conversation(conv_id)
        return jsonify({'code':0})
    except Exception as e:
        return jsonify({'code':1,'msg':str(e)})

#########################消息#############################
@app.route('/api/messages',methods=['GET'])
@login_required
def get_messages():
    conv_id = request.args.get('conversation_id')
    messages = showdata.get_messages(conv_id)
    return jsonify({'code': 0,'data': messages})



########################获取全部信息（管理员专用路由）#####################
@app.route('/admin/messages',methods=['GET'])

def get_all_messages():
    messages = showdata.get_all_messages()
    return jsonify({'code': 0,'data': messages})

#########################消息删除（管理员专用路由）###############
@app.route('/admin/message/<int:msg_id>',methods=['DELETE'])

def delete_message(msg_id):
    showdata.delete_message(msg_id)
    try:
        showdata.delete_message(msg_id)
        return jsonify({'code':0})
    except Exception as e:
        return jsonify({'code':1,'msg':str(e)})

#########################获取回复消息并保存#############################
@app.route('/api/message',methods=['POST'])
@login_required
def save_message():
    data = request.json
    conv_id = data.get('conversation_id')
    content = data.get('content')
    sender = data.get('sender')
    # 保存消息
    new_msg_id = showdata.save_message(conv_id,content,sender)
    # 更新会话标题
    message_count = len(showdata.get_messages(conv_id))
    if message_count == 1:
        showdata.update_conversation_title(conv_id,content[:20] + '...')
    
    return jsonify({'code':0,'data':{'message_id':new_msg_id}})

#######################聊天接口###########################
@app.route('/algo', methods=['POST'])
def algo():
    data = request.json
    conv_id = data.get('conversation_id')
    question = request.json.get('message')

    history = showdata.get_conversation_history(conv_id)
    if question:
        client = OpenAI(
        api_key="none",
        base_url="http://localhost:8998/v1"
        )
        response = client.chat.completions.create(
            model="minimind",
            messages=history,
            stream=False,
        )
        answer = response.choices[0].message.content
        showdata.save_message(conv_id,answer,'bot')
    else:
        return jsonify({
            'code': 500,
            'msg': 'error'
        })
    return jsonify({'code': 0, 'msg': answer})
    
#####################重新生成#############################
@app.route('/api/regenerate',methods=['POST'])
@login_required
def regenerate_message():
    data = request.json
    conv_id = data.get('conversation_id')
    original_content = data.get('original_content')

    if not conv_id or not original_content:
        return jsonify({'code':1,'msg':'参数错误'})
    
    try:
        client = OpenAI(
            api_key="none",
            base_url="http://localhost:8998/v1"
        )
        response = client.chat.completions.create(
            model="minimind",
            messages=[{
                "role": "user",
                "content":original_content
            }],
            stream=False,
        )
        new_content = response.choices[0].message.content

        with connect_db() as db:
            with db.cursor() as cursor:
                sql = """
                select id from messages
                where conversation_id=%s and sender='bot'
                order by created_at desc limit 1
                """
                cursor.execute(sql, (conv_id,))
                last_msg = cursor.fetchone()

                if last_msg:
                    update_sql = """
                    update messages set content=%s where id=%s
                    and conversation_id=%s
                    """
                    cursor.execute(update_sql, (new_content,last_msg['id'],conv_id))
                    db.commit()
        return jsonify({'code':0,'msg':new_content})
    except Exception as e:
        return jsonify({'code':1,'msg':str(e)})
    

################显示数据##############
@app.route('/mysql')
def mysql():
    connection = pymysql.connect(**db_config)  
    try:  
        with connection.cursor() as cursor:  
            # SQL 查询  
            sql = "SELECT * FROM users"  
            cursor.execute(sql)  
            result = cursor.fetchall()  
  
        return render_template('showdata.html', users=result)  
    finally:  
        connection.close()  

@app.route('/delete',methods=['POST'])
def delete():
    data = request.get_json()
    id = data.get('ID')
    print (id)
    
    showdata.delete_students(id)
    if showdata.delete_students(id):  
        return jsonify({'code': 0, 'msg': '删除成功'})
    else:  
        return jsonify({'code': 1, 'msg': '删除失败'})


#######################头像上传###########################
@app.route('/update_avatar', methods=['POST'])
@login_required
def update_avatar():
    avatar_file = request.files.get('avatar')
    if avatar_file and allowed_file(avatar_file.filename):
        filename = secure_filename(avatar_file.filename)
        avatar_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        avatar_path = f'/static/image/{filename}'

        with connect_db() as db:
            with db.cursor() as cursor:
                sql = "UPDATE users SET avatar=%s WHERE id=%s"
                cursor.execute(sql, (avatar_path, current_user.id))
                db.commit()

        return jsonify({'code': 0, 'msg': '头像上传成功'})
    else:
        return jsonify({'code': 1, 'msg': '上传失败，请检查文件类型'})



if __name__ == '__main__':
    app.run(host='0.0.0.0',port=5000,debug=True) 


