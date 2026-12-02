
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, send_from_directory, session
)
from flask_login import (
    LoginManager, login_user, logout_user,
    login_required, current_user
)
from models import (
    db, User, Category, Product, Order, OrderItem,
    ContactMessage, Review, SubCategory, Discount,
    PortfolioItem, PortfolioComment, BlogPost
)
from config import Config
import os
import random
from functools import wraps
from urllib.parse import urlparse, urljoin
from werkzeug.utils import secure_filename


basedir = os.path.abspath(os.path.dirname(__file__))
static_dir = os.path.join(basedir, "static")

app = Flask(
    __name__,
    static_folder=static_dir,
    static_url_path="/static"
)

app.config.from_object(Config)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "برای ادامه باید وارد شوید."


# ==================== مدیریت کاربران ====================

@login_manager.user_loader
def load_user(uid):
    return db.session.get(User, int(uid))


def safe_redirect_target(target):
    """
    جلوگیری از انتقال کاربر به سایت‌های خارجی
    پس از ورود یا ثبت‌نام.
    """

    if not target:
        return url_for("index")

    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))

    if (
        test_url.scheme in ("http", "https")
        and ref_url.netloc == test_url.netloc
    ):
        return target

    return url_for("index")


# ==================== محدودیت کاربران مهمان ====================

@app.before_request
def guest_access_control():

    # فایل‌های استاتیک برای همه آزاد هستند
    if request.endpoint == "static":
        return None

    # ورود و ثبت‌نام برای همه آزاد هستند
    if request.endpoint in ("login", "register"):
        return None

    # کاربران واردشده محدودیتی ندارند
    if current_user.is_authenticated:
        return None

    # جلوگیری از ارسال فرم و درخواست تغییردهنده بدون ورود
    if request.method not in ("GET", "HEAD", "OPTIONS"):

        flash(
            "برای استفاده از امکانات سایت ابتدا وارد حساب کاربری خود شوید.",
            "error"
        )

        return redirect(
            url_for("login", next=request.path)
        )

    return None


# ==================== مدیر سایت ====================

def admin_required(f):

    @wraps(f)
    def wrapper(*args, **kwargs):

        if not current_user.is_authenticated or not current_user.is_admin:
            flash("دسترسی غیرمجاز", "error")
            return redirect(url_for("index"))

        return f(*args, **kwargs)

    return wrapper


# ==================== ساخت دیتابیس ====================

def init_db():

    db.create_all()

    if User.query.count() == 0:

        admin = User(
            username="admin",
            email="admin@sarafilm.ir",
            is_admin=True
        )

        admin.set_password("admin123")

        db.session.add(admin)
        db.session.commit()

    if Category.query.count() == 0:

        cat_music = Category(
            name="تابلو موزیکال",
            slug="music-frame"
        )

        cat_mug = Category(
            name="لیوان حرارتی",
            slug="thermal-mug"
        )

        cat_photo = Category(
            name="قاب عکس",
            slug="photo-frame"
        )

        db.session.add_all([
            cat_music,
            cat_mug,
            cat_photo
        ])

        db.session.commit()

        subcats = [

            SubCategory(
                name="چاپ عکس",
                slug="print-photo",
                category_id=cat_music.id
            ),

            SubCategory(
                name="ترمیم عکس",
                slug="restore-photo",
                category_id=cat_music.id
            ),

            SubCategory(
                name="لیوان حرارتی",
                slug="thermal-cup",
                category_id=cat_mug.id
            ),

            SubCategory(
                name="چاپ تیشرت",
                slug="tshirt-print",
                category_id=cat_mug.id
            ),

            SubCategory(
                name="قاب عکس",
                slug="frame-photo",
                category_id=cat_photo.id
            ),

            SubCategory(
                name="مدال حرارتی",
                slug="thermal-medal",
                category_id=cat_photo.id
            )

        ]

        db.session.add_all(subcats)
        db.session.commit()


# ==================== اطلاعات امکانات سایت ====================

FEATURE_DETAILS = {

    "fast-shipping": {
        "title": "ارسال سریع",
        "icon": "fa-truck-fast",
        "full": "سفارش شما بلافاصله پس از تأیید طراحی، وارد صف تولید می‌شود. محصولات آماده در همان روز کاری بسته‌بندی و تحویل پست می‌شوند."
    },

    "gift-wrap": {
        "title": "بسته‌بندی کادویی",
        "icon": "fa-gift",
        "full": "تمامی سفارشات در جعبه‌های مخصوص هدیه بسته‌بندی می‌شوند. می‌توانید متن کارت تبریک خود را در قسمت توضیحات سفارش بنویسید."
    },

    "custom-design": {
        "title": "طراحی اختصاصی",
        "icon": "fa-palette",
        "full": "می‌توانید عکس، متن یا طرح دلخواه خود را روی محصولات ما چاپ کنید. پیش از شروع تولید، پیش‌نمایش طراحی نهایی برایتان ارسال می‌شود."
    },

    "real-support": {
        "title": "پشتیبانی واقعی",
        "icon": "fa-headset",
        "full": "تیم پشتیبانی ما از طریق راه‌های ارتباطی سایت پاسخگوی شماست."
    }

}


# ==================== صفحات عمومی ====================

@app.route("/support")
def support():

    return render_template("support.html")


@app.route("/feature/<slug>")
def feature_detail(slug):

    data = FEATURE_DETAILS.get(slug)

    if not data:
        flash("صفحه مورد نظر یافت نشد.", "error")
        return redirect(url_for("index"))

    return render_template(
        "feature.html",
        feature=data
    )


@app.route("/about")
def about():

    return render_template("about.html")


@app.route("/faq")
def faq():

    return render_template("faq.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        contact_info = request.form.get("contact", "").strip()
        message = request.form.get("message", "").strip()

        if name and contact_info and message:

            new_msg = ContactMessage(
                name=name,
                contact=contact_info,
                message=message
            )

            db.session.add(new_msg)
            db.session.commit()

            flash(
                "پیام شما با موفقیت ارسال شد.",
                "success"
            )

        else:

            flash(
                "لطفاً تمام فیلدها را پر کنید.",
                "error"
            )

        return redirect(url_for("contact"))

    return render_template("contact.html")


@app.route("/")
def index():

    category_slug = request.args.get("category", "all")
    subcategory_slug = request.args.get("subcategory", "")
    search_q = request.args.get("q", "").strip()

    q = Product.query

    if category_slug != "all":

        cat = Category.query.filter_by(
            slug=category_slug
        ).first()

        if cat:
            q = q.filter_by(category_id=cat.id)

    if subcategory_slug:

        subcat = SubCategory.query.filter_by(
            slug=subcategory_slug
        ).first()

        if subcat:
            q = q.filter_by(subcategory_id=subcat.id)

    if search_q:
        q = q.filter(Product.name.contains(search_q))

    products = q.order_by(
        Product.id.desc()
    ).all()

    categories = Category.query.all()

    active_discount = Discount.query.filter_by(
        is_active=True
    ).first()

    return render_template(
        "index.html",
        products=products,
        categories=categories,
        current_category=category_slug,
        current_subcategory=subcategory_slug,
        search_q=search_q,
        active_discount=active_discount
    )


@app.route("/product/<int:pid>")
def product_detail(pid):

    product = Product.query.get_or_404(pid)

    related = Product.query.filter(
        Product.category_id == product.category_id,
        Product.id != product.id
    ).limit(4).all()

    reviews = Review.query.filter_by(
        product_id=pid
    ).order_by(
        Review.created_at.desc()
    ).all()

    return render_template(
        "product.html",
        product=product,
        related=related,
        reviews=reviews
    )


@app.route("/product/<int:pid>/review", methods=["POST"])
@login_required
def add_review(pid):

    product = Product.query.get_or_404(pid)

    try:
        rating = int(request.form.get("rating", 5))
    except (TypeError, ValueError):
        rating = 5

    rating = max(1, min(rating, 5))

    comment = request.form.get(
        "comment", ""
    ).strip()

    if len(comment) < 5:

        flash(
            "متن نظر باید حداقل ۵ کاراکتر باشد.",
            "error"
        )

        return redirect(
            url_for("product_detail", pid=pid)
        )

    new_review = Review(
        user_id=current_user.id,
        product_id=product.id,
        rating=rating,
        comment=comment
    )

    db.session.add(new_review)
    db.session.commit()

    flash(
        "نظر شما با موفقیت ثبت شد.",
        "success"
    )

    return redirect(
        url_for("product_detail", pid=pid)
    )


# ==================== نمونه کارها ====================

@app.route("/portfolio")
def portfolio():

    items = PortfolioItem.query.order_by(
        PortfolioItem.created_at.desc()
    ).all()

    return render_template(
        "portfolio.html",
        items=items
    )


@app.route("/portfolio/<int:item_id>/comment", methods=["POST"])
@login_required
def add_portfolio_comment(item_id):

    item = PortfolioItem.query.get_or_404(item_id)

    comment_text = request.form.get(
        "comment", ""
    ).strip()

    if len(comment_text) < 3:

        flash(
            "متن نظر خیلی کوتاه است.",
            "error"
        )

        return redirect(url_for("portfolio"))

    new_comment = PortfolioComment(
        item_id=item.id,
        user_id=current_user.id,
        comment=comment_text
    )

    db.session.add(new_comment)
    db.session.commit()

    flash(
        "نظر شما ثبت شد.",
        "success"
    )

    return redirect(url_for("portfolio"))


# ==================== وبلاگ عمومی ====================

@app.route("/blog")
def blog():

    posts = BlogPost.query.order_by(
        BlogPost.created_at.desc()
    ).all()

    return render_template(
        "blog.html",
        posts=posts
    )


@app.route("/blog/<slug>")
def blog_post(slug):

    post = BlogPost.query.filter_by(
        slug=slug
    ).first_or_404()

    return render_template(
        "blog_post.html",
        post=post
    )


# ==================== ورود ====================

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("index"))

    # ذخیره مقصد موردنظر کاربر برای بعد از ورود
    if request.method == "GET":

        next_url = request.args.get("next")

        if next_url:
            session["after_login"] = safe_redirect_target(next_url)

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        user = User.query.filter_by(
            username=username
        ).first()

        if user and user.check_password(password):

            login_user(user, remember=True)

            next_url = session.pop(
                "after_login", None
            )

            flash(
                "با موفقیت وارد حساب خود شدید.",
                "success"
            )

            return redirect(
                next_url or url_for("index")
            )

        flash(
            "نام کاربری یا رمز عبور اشتباه است.",
            "error"
        )

    return render_template("login.html")


# ==================== ثبت نام ====================

@app.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not username or not email or len(password) < 8:

            flash(
                "همه فیلدها را پر کنید (رمز حداقل ۸ کاراکتر).",
                "error"
            )

            return redirect(url_for("register"))

        if password != confirm_password:

            flash(
                "رمز عبور با تکرار آن مطابقت ندارد.",
                "error"
            )

            return redirect(url_for("register"))

        if (
            not any(c.isupper() for c in password)
            or not any(c.islower() for c in password)
        ):

            flash(
                "رمز عبور باید شامل حروف بزرگ و کوچک انگلیسی باشد.",
                "error"
            )

            return redirect(url_for("register"))

        existing_user = User.query.filter(
            (User.username == username)
            | (User.email == email)
        ).first()

        if existing_user:

            flash(
                "نام کاربری یا ایمیل قبلاً ثبت شده است.",
                "error"
            )

            return redirect(url_for("register"))

        user = User(
            username=username,
            email=email
        )

        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        login_user(user)

        next_url = session.pop(
            "after_login", None
        )

        flash(
            "حساب کاربری شما با موفقیت ساخته شد. خوش آمدید!",
            "success"
        )

        return redirect(
            next_url or url_for("index")
        )

    return render_template("register.html")


# ==================== خروج ====================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    flash(
        "با موفقیت از حساب خود خارج شدید.",
        "success"
    )

    return redirect(url_for("index"))


# ==================== پروفایل ====================

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    if request.method == "POST":

        current_user.phone = request.form.get(
            "phone", ""
        ).strip()

        current_user.address = request.form.get(
            "address", ""
        ).strip()

        db.session.commit()

        flash(
            "اطلاعات شما با موفقیت ذخیره شد.",
            "success"
        )

        return redirect(url_for("profile"))

    orders = Order.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Order.created_at.desc()
    ).all()

    return render_template(
        "profile.html",
        orders=orders
    )


# ==================== دانلود فایل ====================

@app.route("/download/<path:filename>")
@login_required
@admin_required
def download_file(filename):

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename,
        as_attachment=True
    )


# ==================== پنل مدیریت ====================

@app.route("/admin")
@login_required
@admin_required
def admin_dashboard():

    return render_template(
        "admin/dashboard.html",
        products_count=Product.query.count(),
        orders_count=Order.query.count(),
        users_count=User.query.count(),
        messages_count=ContactMessage.query.count(),
        blog_count=BlogPost.query.count()
    )


# ==================== مدیریت محصولات ====================

@app.route("/admin/products")
@login_required
@admin_required
def admin_products():

    products = Product.query.order_by(
        Product.id.desc()
    ).all()

    categories = Category.query.all()

    return render_template(
        "admin/products.html",
        products=products,
        categories=categories
    )


@app.route("/admin/products/add", methods=["POST"])
@login_required
@admin_required
def admin_add_product():

    name = request.form.get(
        "name", ""
    ).strip()

    cat_id = int(
        request.form.get("category_id")
    )

    subcat_id = request.form.get(
        "subcategory_id"
    )

    subcat_id = int(subcat_id) if subcat_id else None

    price = int(
        request.form.get("price")
    )

    old_price = request.form.get("old_price")

    description = request.form.get(
        "description", ""
    )

    is_customizable = bool(
        request.form.get("is_customizable")
    )

    dimensions = request.form.get(
        "dimensions", ""
    )

    material = request.form.get(
        "material", ""
    )

    preparation_time = request.form.get(
        "preparation_time", ""
    )

    warranty = request.form.get(
        "warranty", ""
    )

    image_file = request.files.get("image_file")

    image_url = request.form.get(
        "image_url", ""
    ).strip()

    final_image = None

    if image_file and image_file.filename:

        filename = secure_filename(
            image_file.filename
        )

        filename = f"{random.randint(1000, 9999)}_{filename}"

        image_file.save(
            os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )
        )

        final_image = f"/static/uploads/{filename}"

    elif image_url:

        final_image = image_url

    product = Product(
        name=name,
        category_id=cat_id,
        subcategory_id=subcat_id,
        price=price,
        old_price=int(old_price) if old_price else None,
        image=final_image,
        description=description,
        is_customizable=is_customizable,
        dimensions=dimensions,
        material=material,
        preparation_time=preparation_time,
        warranty=warranty
    )

    db.session.add(product)
    db.session.commit()

    flash(
        "محصول اضافه شد.",
        "success"
    )

    return redirect(
        url_for("admin_products")
    )


@app.route("/admin/products/delete/<int:pid>", methods=["POST"])
@login_required
@admin_required
def admin_delete_product(pid):

    product = Product.query.get_or_404(pid)

    if (
        product.image
        and product.image.startswith("/static/uploads/")
    ):

        file_path = os.path.join(
            app.root_path,
            product.image.lstrip("/")
        )

        if os.path.exists(file_path):
            os.remove(file_path)

    db.session.delete(product)
    db.session.commit()

    flash(
        "محصول و عکس آن حذف شد.",
        "success"
    )

    return redirect(
        url_for("admin_products")
    )


# ==================== مدیریت سفارشات ====================

@app.route("/admin/orders")
@login_required
@admin_required
def admin_orders():

    orders = Order.query.order_by(
        Order.created_at.desc()
    ).all()

    return render_template(
        "admin/orders.html",
        orders=orders
    )


@app.route("/admin/orders/<int:oid>")
@login_required
@admin_required
def admin_order_details(oid):

    order = Order.query.get_or_404(oid)

    return render_template(
        "admin/order_details.html",
        order=order
    )


@app.route("/admin/orders/<int:oid>/status", methods=["POST"])
@login_required
@admin_required
def admin_change_status(oid):

    order = Order.query.get_or_404(oid)

    order.status = request.form.get("status")

    db.session.commit()

    flash(
        "وضعیت سفارش با موفقیت تغییر کرد.",
        "success"
    )

    return redirect(
        url_for("admin_orders")
    )


# ==================== مدیریت پیام ها ====================

@app.route("/admin/messages")
@login_required
@admin_required
def admin_messages():

    msgs = ContactMessage.query.order_by(
        ContactMessage.created_at.desc()
    ).all()

    return render_template(
        "admin/messages.html",
        messages=msgs
    )


@app.route("/admin/messages/reply/<int:mid>", methods=["POST"])
@login_required
@admin_required
def admin_reply_message(mid):

    msg = ContactMessage.query.get_or_404(mid)

    reply_text = request.form.get(
        "reply_text", ""
    ).strip()

    if reply_text:

        msg.reply = reply_text

        db.session.commit()

        flash(
            "پاسخ شما ثبت شد.",
            "success"
        )

    return redirect(
        url_for("admin_messages")
    )


# ==================== مدیریت کد تخفیف ====================

@app.route("/admin/discounts")
@login_required
@admin_required
def admin_discounts():

    discounts = Discount.query.all()

    return render_template(
        "admin/discounts.html",
        discounts=discounts
    )


@app.route("/admin/discounts/add", methods=["POST"])
@login_required
@admin_required
def admin_add_discount():

    code = request.form.get(
        "code", ""
    ).strip()

    percent = int(
        request.form.get("percent")
    )

    description = request.form.get(
        "description", ""
    )

    new_discount = Discount(
        code=code,
        percent=percent,
        description=description
    )

    db.session.add(new_discount)
    db.session.commit()

    flash(
        "کد تخفیف اضافه شد.",
        "success"
    )

    return redirect(
        url_for("admin_discounts")
    )


@app.route("/admin/discounts/delete/<int:did>", methods=["POST"])
@login_required
@admin_required
def admin_delete_discount(did):

    discount = Discount.query.get_or_404(did)

    db.session.delete(discount)
    db.session.commit()

    flash(
        "کد تخفیف حذف شد.",
        "success"
    )

    return redirect(
        url_for("admin_discounts")
    )


@app.route("/admin/discounts/toggle/<int:did>", methods=["POST"])
@login_required
@admin_required
def admin_toggle_discount(did):

    discount = Discount.query.get_or_404(did)

    discount.is_active = not discount.is_active

    db.session.commit()

    flash(
        "وضعیت کد تخفیف تغییر کرد.",
        "success"
    )

    return redirect(
        url_for("admin_discounts")
    )


# ==================== مدیریت نمونه کارها ====================

@app.route("/admin/portfolio")
@login_required
@admin_required
def admin_portfolio():

    items = PortfolioItem.query.order_by(
        PortfolioItem.created_at.desc()
    ).all()

    return render_template(
        "admin/portfolio_admin.html",
        items=items
    )


@app.route("/admin/portfolio/add", methods=["POST"])
@login_required
@admin_required
def admin_add_portfolio():

    title = request.form.get(
        "title", ""
    ).strip()

    description = request.form.get(
        "description", ""
    )

    image_file = request.files.get("image")

    image_url = None

    if image_file and image_file.filename:

        filename = secure_filename(
            image_file.filename
        )

        filename = f"port_{random.randint(1000, 9999)}_{filename}"

        image_file.save(
            os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )
        )

        image_url = f"/static/uploads/{filename}"

    item = PortfolioItem(
        title=title,
        description=description,
        image=image_url
    )

    db.session.add(item)
    db.session.commit()

    flash(
        "نمونه کار اضافه شد.",
        "success"
    )

    return redirect(
        url_for("admin_portfolio")
    )


@app.route("/admin/portfolio/delete/<int:pid>", methods=["POST"])
@login_required
@admin_required
def admin_delete_portfolio(pid):

    item = PortfolioItem.query.get_or_404(pid)

    if (
        item.image
        and item.image.startswith("/static/uploads/")
    ):

        file_path = os.path.join(
            app.root_path,
            item.image.lstrip("/")
        )

        if os.path.exists(file_path):
            os.remove(file_path)

    db.session.delete(item)
    db.session.commit()

    flash(
        "نمونه کار حذف شد.",
        "success"
    )

    return redirect(
        url_for("admin_portfolio")
    )


# ==================== مدیریت وبلاگ ====================

@app.route("/admin/blog", methods=["GET", "POST"])
@login_required
@admin_required
def admin_blog():

    if request.method == "POST":

        title = request.form.get(
            "title", ""
        ).strip()

        slug = request.form.get(
            "slug", ""
        ).strip()

        content = request.form.get(
            "content", ""
        ).strip()

        author = request.form.get(
            "author", ""
        ).strip() or "تیم سارای فیلم"

        if not title or not slug or not content:

            flash(
                "لطفاً عنوان، نامک و متن مقاله را وارد کنید.",
                "error"
            )

            return redirect(
                url_for("admin_blog")
            )

        existing_post = BlogPost.query.filter_by(
            slug=slug
        ).first()

        if existing_post:

            flash(
                "این نامک قبلاً استفاده شده است.",
                "error"
            )

            return redirect(
                url_for("admin_blog")
            )

        post = BlogPost(
            title=title,
            slug=slug,
            content=content,
            author=author
        )

        db.session.add(post)
        db.session.commit()

        flash(
            "مقاله با موفقیت منتشر شد.",
            "success"
        )

        return redirect(
            url_for("admin_blog")
        )

    posts = BlogPost.query.order_by(
        BlogPost.created_at.desc()
    ).all()

    return render_template(
        "admin/manage_blog.html",
        posts=posts
    )


@app.route("/admin/blog/edit/<int:post_id>", methods=["POST"])
@login_required
@admin_required
def admin_edit_blog(post_id):

    post = BlogPost.query.get_or_404(post_id)

    title = request.form.get(
        "title", ""
    ).strip()

    slug = request.form.get(
        "slug", ""
    ).strip()

    content = request.form.get(
        "content", ""
    ).strip()

    author = request.form.get(
        "author", ""
    ).strip() or "تیم سارای فیلم"

    if not title or not slug or not content:

        flash(
            "تمام فیلدهای ضروری را تکمیل کنید.",
            "error"
        )

        return redirect(
            url_for("admin_blog")
        )

    duplicate = BlogPost.query.filter(
        BlogPost.slug == slug,
        BlogPost.id != post.id
    ).first()

    if duplicate:

        flash(
            "این نامک برای مقاله دیگری ثبت شده است.",
            "error"
        )

        return redirect(
            url_for("admin_blog")
        )

    post.title = title
    post.slug = slug
    post.content = content
    post.author = author

    db.session.commit()

    flash(
        "مقاله با موفقیت ویرایش شد.",
        "success"
    )

    return redirect(
        url_for("admin_blog")
    )


@app.route("/admin/blog/delete/<int:post_id>", methods=["POST"])
@login_required
@admin_required
def admin_delete_blog(post_id):

    post = BlogPost.query.get_or_404(post_id)

    db.session.delete(post)
    db.session.commit()

    flash(
        "مقاله با موفقیت حذف شد.",
        "success"
    )

    return redirect(
        url_for("admin_blog")
    )


# ==================== صفحه 404 ====================

@app.errorhandler(404)
def page_not_found(e):

    return render_template("404.html"), 404


# ==================== اجرای سایت ====================

if __name__ == "__main__":

    with app.app_context():
        init_db()

    print("\n" + "=" * 50)
    print("سارای فیلم - فروشگاه در حال اجراست")
    print("http://localhost:5000")
    print("نام کاربری مدیر: admin_film")
    print("رمز اولیه مدیر: admin_saray12")
    print("=" * 50 + "\n")

    app.run(
        debug=True,
        host="0.0.0.0",
        port=5000
    )
