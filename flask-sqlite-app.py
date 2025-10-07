from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from functools import wraps
import os
import hashlib

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'dev-secret-key'  # 用於 session 與 flash (測試用)

# 管理員設定 (實際使用時應該從環境變數或配置檔讀取)
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD_HASH = hashlib.sha256('admin123'.encode()).hexdigest()  # 預設密碼: admin123

# 確保 instance 目錄存在
os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)

db = SQLAlchemy(app)

# Models
class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=True)
    description = db.Column(db.Text, nullable=True)
    published = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Item {self.title}>"

# 初始化資料庫（第一次啟動時）
with app.app_context():
    db.create_all()

# Helper: admin mode toggle
@app.context_processor
def inject_admin_logged_in():
    return dict(admin_logged_in=session.get('admin_logged_in', False))

# 管理員身份驗證裝飾器
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('請先登入管理員帳號', 'warning')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# 密碼雜湊函數
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Routes
# @app.route('/')
# def index():
#     # 顯示已發佈項目（若 admin 模式開啟，顯示所有項目）
#     q = request.args.get('q', '').strip()
#     category = request.args.get('category', '').strip()

#     query = Item.query
#     if not session.get('admin_logged_in'):
#         query = query.filter_by(published=True)

#     if q:
#         query = query.filter(Item.title.ilike(f"%{q}%"))
#     if category:
#         query = query.filter(Item.category == category)

#     items = query.order_by(Item.created_at.desc()).all()
#     categories = [c[0] for c in db.session.query(Item.category).distinct().all() if c[0]]
#     return render_template('index.html', items=items, q=q, category=category, categories=categories)

@app.route('/')
def index():
    # 取得參數
    q = request.args.get('q', '').strip()
    category = request.args.get('category', '').strip()
    sort_order = request.args.get('sort', 'desc')
    page = request.args.get('page', 1, type=int)  # 🔹 新增：頁數，預設 1
    per_page = 10  # 每頁顯示 10 筆資料

    query = Item.query
    if not session.get('admin_logged_in'):
        query = query.filter_by(published=True)

    if q:
        query = query.filter(Item.title.ilike(f"%{q}%"))
    if category:
        query = query.filter(Item.category == category)

    if sort_order == 'asc':
        query = query.order_by(Item.created_at.asc())
    else:
        query = query.order_by(Item.created_at.desc())

    # 🔹 分頁查詢
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    items = pagination.items  # 當前頁資料

    categories = [c[0] for c in db.session.query(Item.category).distinct().all() if c[0]]

    return render_template(
        'index.html',
        items=items,
        q=q,
        category=category,
        categories=categories,
        sort_order=sort_order,
        admin_logged_in=session.get('admin_logged_in', False),
        pagination=pagination  # 🔹 新增：傳給模板
    )

@app.route('/submit', methods=['GET', 'POST'])
def submit():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        publish = request.form.get('publish') == 'on'

        if not title:
            flash('標題不能為空', 'warning')
            return redirect(url_for('submit'))

        item = Item(title=title, category=category, description=description, published=publish)
        db.session.add(item)
        db.session.commit()
        flash('已送出項目', 'success')
        return redirect(url_for('index'))

    return render_template('submit.html')

@app.route('/item/<int:item_id>')
def detail(item_id):
    item = Item.query.get_or_404(item_id)
    if not item.published and not session.get('admin_logged_in'):
        flash('此項目尚未發佈', 'warning')
        return redirect(url_for('index'))
    return render_template('detail.html', item=item)

# @app.route('/search')
# def search():
#     q = request.args.get('q', '').strip()
#     query = Item.query
#     if not session.get('admin_logged_in'):
#         query = query.filter_by(published=True)
#     if q:
#        query = query.filter(Item.title.ilike(f"%{q}%") | Item.description.ilike(f"%{q}%"))
#     items = query.order_by(Item.created_at.desc()).all()
#     return render_template('search.html', items=items, q=q)
@app.route('/search')
def search():
    q = request.args.get('q', '').strip()
    target = request.args.get('target', 'all')  # 新增：搜尋目標，下拉選單傳來

    query = Item.query
    if not session.get('admin_logged_in'):
        query = query.filter_by(published=True)

    if q:
        if target == 'title':
            query = query.filter(Item.title.ilike(f"%{q}%"))
        elif target == 'description':
            query = query.filter(Item.description.ilike(f"%{q}%"))
        else:  # all
            query = query.filter(Item.title.ilike(f"%{q}%") | Item.description.ilike(f"%{q}%"))

    items = query.order_by(Item.created_at.desc()).all()
    return render_template('search.html', items=items, q=q, target=target)



# 管理員登入頁面
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        if username == ADMIN_USERNAME and hash_password(password) == ADMIN_PASSWORD_HASH:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            flash('登入成功！', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('帳號或密碼錯誤', 'danger')
    
    return render_template('admin_login.html')

# 管理員登出
@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    flash('已登出管理員帳號', 'info')
    return redirect(url_for('index'))

# 管理員主控台
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    # 統計資料
    total_items = Item.query.count()
    published_items = Item.query.filter_by(published=True).count()
    unpublished_items = total_items - published_items
    categories = db.session.query(Item.category, db.func.count(Item.id)).group_by(Item.category).all()
    
    stats = {
        'total': total_items,
        'published': published_items,
        'unpublished': unpublished_items,
        'categories': categories
    }
    
    return render_template('admin_dashboard.html', stats=stats)

# 舊的 toggle_admin 路由 (保留相容性)
@app.route('/toggle_admin')
def toggle_admin():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_logout'))
    else:
        return redirect(url_for('admin_login'))

# 項目管理頁面
@app.route('/admin/items')
@admin_required
def admin_items():
    page = request.args.get('page', 1, type=int)
    per_page = 15
    
    # 篩選參數
    category_filter = request.args.get('category', '')
    status_filter = request.args.get('status', '')  # 'published', 'unpublished', 'all'
    
    query = Item.query
    
    if category_filter:
        query = query.filter(Item.category == category_filter)
    
    if status_filter == 'published':
        query = query.filter(Item.published == True)
    elif status_filter == 'unpublished':
        query = query.filter(Item.published == False)
    
    pagination = query.order_by(Item.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    categories = [c[0] for c in db.session.query(Item.category).distinct().all() if c[0]]
    
    return render_template('admin_items.html', 
                         pagination=pagination, 
                         categories=categories,
                         current_category=category_filter,
                         current_status=status_filter)

# 新增項目頁面
@app.route('/admin/items/new', methods=['GET', 'POST'])
@admin_required
def admin_new_item():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        published = request.form.get('published') == 'on'
        
        if not title:
            flash('標題不能為空', 'danger')
            return render_template('admin_item_form.html')
        
        try:
            item = Item(title=title, category=category, description=description, published=published)
            db.session.add(item)
            db.session.commit()
            flash(f'項目「{title}」已成功建立', 'success')
            return redirect(url_for('admin_items'))
        except Exception as e:
            db.session.rollback()
            flash(f'建立項目失敗：{str(e)}', 'danger')
    
    return render_template('admin_item_form.html', item=None)

# 編輯項目頁面
@app.route('/admin/items/<int:item_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_edit_item(item_id):
    item = Item.query.get_or_404(item_id)
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        published = request.form.get('published') == 'on'
        
        if not title:
            flash('標題不能為空', 'danger')
            return render_template('admin_item_form.html', item=item)
        
        try:
            item.title = title
            item.category = category
            item.description = description
            item.published = published
            db.session.commit()
            flash(f'項目「{title}」已成功更新', 'success')
            return redirect(url_for('admin_items'))
        except Exception as e:
            db.session.rollback()
            flash(f'更新項目失敗：{str(e)}', 'danger')
    
    return render_template('admin_item_form.html', item=item)

# 刪除項目
@app.route('/admin/items/<int:item_id>/delete', methods=['POST'])
@admin_required
def admin_delete_item(item_id):
    item = Item.query.get_or_404(item_id)
    title = item.title
    
    try:
        db.session.delete(item)
        db.session.commit()
        flash(f'項目「{title}」已成功刪除', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'刪除項目失敗：{str(e)}', 'danger')
    
    return redirect(url_for('admin_items'))

# 批量操作
@app.route('/admin/items/batch', methods=['POST'])
@admin_required
def admin_batch_operations():
    action = request.form.get('batch_action')
    item_ids = request.form.getlist('item_ids')
    
    if not item_ids:
        flash('請選擇至少一個項目', 'warning')
        return redirect(url_for('admin_items'))
    
    try:
        items = Item.query.filter(Item.id.in_(item_ids)).all()
        
        if action == 'publish':
            for item in items:
                item.published = True
            db.session.commit()
            flash(f'已批量發佈 {len(items)} 個項目', 'success')
        
        elif action == 'unpublish':
            for item in items:
                item.published = False
            db.session.commit()
            flash(f'已批量取消發佈 {len(items)} 個項目', 'success')
        
        elif action == 'delete':
            for item in items:
                db.session.delete(item)
            db.session.commit()
            flash(f'已批量刪除 {len(items)} 個項目', 'success')
        
        else:
            flash('無效的操作', 'danger')
    
    except Exception as e:
        db.session.rollback()
        flash(f'批量操作失敗：{str(e)}', 'danger')
    
    return redirect(url_for('admin_items'))

# 舊的 admin 路由 (保留相容性)
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    # 重定向到新的管理介面
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))
    else:
        return redirect(url_for('admin_login'))



# 快速切換發佈狀態
@app.route('/admin/items/<int:item_id>/toggle_publish', methods=['POST'])
@admin_required
def admin_toggle_publish(item_id):
    item = Item.query.get_or_404(item_id)
    
    try:
        item.published = not item.published
        db.session.commit()
        status = '已發佈' if item.published else '未發佈'
        flash(f'項目「{item.title}」狀態已更新為：{status}', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'更新狀態失敗：{str(e)}', 'danger')
    
    return redirect(request.referrer or url_for('admin_items'))

# API 路由 - 獲取項目資料 (JSON)
@app.route('/api/admin/items')
@admin_required
def api_admin_items():
    items = Item.query.order_by(Item.created_at.desc()).all()
    return jsonify([
        {
            'id': item.id,
            'title': item.title,
            'category': item.category,
            'description': item.description,
            'published': item.published,
            'created_at': item.created_at.isoformat()
        } for item in items
    ])

if __name__ == '__main__':
    app.run(debug=True)