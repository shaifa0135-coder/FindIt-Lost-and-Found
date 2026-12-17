
from functools import wraps
from datetime import date
from pathlib import Path
from uuid import uuid4

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, session
)
from werkzeug.security import generate_password_hash, check_password_hash

from app.models import get_db_connection

main = Blueprint("main", __name__)


# Record an activity without interrupting the main operation
def record_activity(user_id, action):
    connection = None

    try:
        connection = get_db_connection()

        connection.execute(
            """
            INSERT INTO activity_logs (user_id, action)
            VALUES (?, ?)
            """,
            (user_id, action)
        )

        connection.commit()

    except Exception:
        if connection:
            connection.rollback()

    finally:
        if connection:
            connection.close()


# Create a notification inside the current database transaction
def create_notification(connection, user_id, message, link=None):
    connection.execute(
        """
        INSERT INTO notifications (user_id, message, link)
        VALUES (?, ?, ?)
        """,
        (user_id, message, link)
    )


# Authentication protection
def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("main.login"))

        return route_function(*args, **kwargs)

    return wrapper


# Admin-only access protection
def admin_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("main.login"))

        connection = get_db_connection()

        user = connection.execute(
            "SELECT role FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()

        connection.close()

        if not user or user["role"] != "admin":
            flash("Access denied. Admin privileges required.", "error")
            return redirect(url_for("main.dashboard"))

        return route_function(*args, **kwargs)

    return wrapper


# ==============================
# HOME PAGE
# ==============================

@main.route("/")
def home():
    return render_template("index.html")


# ==============================
# USER REGISTRATION
# ==============================

@main.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("Please complete all fields.", "error")
            return redirect(url_for("main.register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("main.register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("main.register"))

        password_hash = generate_password_hash(password)
        connection = get_db_connection()

        try:
            cursor = connection.execute(
                """
                INSERT INTO users (name, email, password)
                VALUES (?, ?, ?)
                """,
                (name, email, password_hash)
            )

            new_user_id = cursor.lastrowid

            connection.execute(
                """
                INSERT INTO activity_logs (user_id, action)
                VALUES (?, ?)
                """,
                (new_user_id, "Created a new account")
            )

            connection.commit()

            flash("Account created successfully. Please log in.", "success")
            return redirect(url_for("main.login"))

        except Exception as error:
            connection.rollback()

            if "UNIQUE constraint failed" in str(error):
                flash("An account with this email already exists.", "error")
            else:
                flash("Could not create your account. Please try again.", "error")

            return redirect(url_for("main.register"))

        finally:
            connection.close()

    return render_template("register.html")


# ==============================
# USER LOGIN
# ==============================

@main.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()

        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        connection.close()

        if user and check_password_hash(user["password"], password):

            record_activity(user["id"], "Logged in")

            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_role"] = user["role"]

            flash("Welcome back, " + user["name"] + "!", "success")
            return redirect(url_for("main.dashboard"))

        flash("Invalid email or password.", "error")
        return redirect(url_for("main.login"))

    return render_template("login.html")


# ==============================
# USER DASHBOARD
# ==============================

@main.route("/dashboard")
@login_required
def dashboard():

    user_id = session["user_id"]

    connection = get_db_connection()

    total_reports = connection.execute(
        "SELECT COUNT(*) FROM items WHERE user_id = ?",
        (user_id,)
    ).fetchone()[0]

    lost_count = connection.execute(
        """
        SELECT COUNT(*) FROM items
        WHERE user_id = ? AND LOWER(item_type) = 'lost'
        """,
        (user_id,)
    ).fetchone()[0]

    found_count = connection.execute(
        """
        SELECT COUNT(*) FROM items
        WHERE user_id = ? AND LOWER(item_type) = 'found'
        """,
        (user_id,)
    ).fetchone()[0]

    pending_claims = connection.execute(
        """
        SELECT COUNT(*)
        FROM claims
        JOIN items ON claims.item_id = items.id
        WHERE items.user_id = ? AND claims.status = 'Pending'
        """,
        (user_id,)
    ).fetchone()[0]

    # Get the number of unread notifications for the current user
    unread_count = connection.execute(
        """
        SELECT COUNT(*)
        FROM notifications
        WHERE user_id = ? AND is_read = 0
        """,
        (user_id,)
    ).fetchone()[0]

    recent_items = connection.execute(
        """
        SELECT * FROM items
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 5
        """,
        (user_id,)
    ).fetchall()

    recent_claims = connection.execute(
        """
        SELECT claims.*, items.title AS item_title,
               users.name AS claimant_name
        FROM claims
        JOIN items ON claims.item_id = items.id
        JOIN users ON claims.user_id = users.id
        WHERE items.user_id = ?
        ORDER BY claims.created_at DESC
        LIMIT 5
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "dashboard.html",
        total_reports=total_reports,
        lost_count=lost_count,
        found_count=found_count,
        pending_claims=pending_claims,
        recent_items=recent_items,
        recent_claims=recent_claims,
        unread_count=unread_count
    )


# ==============================
# REPORT LOST OR FOUND ITEM
# ==============================

@main.route("/report", methods=["GET", "POST"])
@login_required
def report_item():

    
    if request.method == "POST":

        item_type = request.form.get("item_type", "").strip().title()
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        item_date = request.form.get("item_date", "").strip()

        allowed_types = {"Lost", "Found"}
        allowed_categories = {
            "Electronics", "Documents", "Bags", "Clothing",
            "Accessories", "Keys", "Other"
        }

        if not all([
            item_type, title, category,
            description, location, item_date
        ]):
            flash("Please complete all report fields.", "error")
            return redirect(url_for("main.report_item"))

        if item_type not in allowed_types:
            flash("Invalid report type.", "error")
            return redirect(url_for("main.report_item"))

        if category not in allowed_categories:
            flash("Invalid item category.", "error")
            return redirect(url_for("main.report_item"))

        if (
            len(title) > 100
            or len(description) > 1500
            or len(location) > 200
        ):
            flash("One or more fields exceed the allowed length.", "error")
            return redirect(url_for("main.report_item"))

        try:
            selected_date = date.fromisoformat(item_date)

            if selected_date > date.today():
                flash("The item date cannot be in the future.", "error")
                return redirect(url_for("main.report_item"))

        except ValueError:
            flash("Please provide a valid date.", "error")
            return redirect(url_for("main.report_item"))

        # IMAGE UPLOAD
        saved_image_path = None
        image_db_path = None

        uploaded_file = request.files.get("item_image")

        if uploaded_file and uploaded_file.filename:

            image_data = uploaded_file.read(5 * 1024 * 1024 + 1)

            if not image_data:
                flash("The selected image is empty.", "error")
                return redirect(url_for("main.report_item"))

            if len(image_data) > 5 * 1024 * 1024:
                flash("Image size must not exceed 5 MB.", "error")
                return redirect(url_for("main.report_item"))

            if image_data.startswith(b"\x89PNG\r\n\x1a\n"):
                extension = ".png"

            elif image_data.startswith(b"\xff\xd8\xff"):
                extension = ".jpg"

            elif (
                image_data.startswith(b"RIFF")
                and image_data[8:12] == b"WEBP"
            ):
                extension = ".webp"

            else:
                flash("Invalid image. Please upload PNG, JPG, JPEG or WEBP.", "error")
                return redirect(url_for("main.report_item"))

            upload_folder = (
                Path(__file__).resolve().parent
                / "static"
                / "uploads"
            )

            upload_folder.mkdir(parents=True, exist_ok=True)

            image_filename = f"{uuid4().hex}{extension}"
            saved_image_path = upload_folder / image_filename
            image_db_path = f"uploads/{image_filename}"

            saved_image_path.write_bytes(image_data)

        connection = get_db_connection()

        try:
            connection.execute(
                """
                INSERT INTO items (
                    user_id, title, category, description,
                    location, item_date, item_type, image, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Open')
                """,
                (
                    session["user_id"],
                    title,
                    category,
                    description,
                    location,
                    item_date,
                    item_type,
                    image_db_path
                )
            )

            connection.execute(
                """
                INSERT INTO activity_logs (user_id, action)
                VALUES (?, ?)
                """,
                (
                    session["user_id"],
                    f"Submitted a {item_type.lower()} item report: {title}"
                )
            )

            connection.commit()

            flash("Your item report was submitted successfully!", "success")
            return redirect(url_for("main.dashboard"))

        except Exception:
            connection.rollback()

            if saved_image_path and saved_image_path.exists():
                saved_image_path.unlink()

            flash("Could not submit your report. Please try again.", "error")
            return redirect(url_for("main.report_item"))

        finally:
            connection.close()

    return render_template("report.html")


@main.route("/edit-report/<int:item_id>", methods=["GET", "POST"])
@login_required
def edit_report(item_id):
    user_id = session["user_id"]

    connection = get_db_connection()
    new_image_path = None
    old_image_path = None

    try:
        item = connection.execute(
            """
            SELECT * FROM items
            WHERE id = ? AND user_id = ?
            """,
            (item_id, user_id)
        ).fetchone()

        if not item:
            flash("Report not found or you do not have permission to edit it.", "error")
            return redirect(url_for("main.dashboard"))

        if request.method == "POST":
            item_type = request.form.get("item_type", "").strip().title()
            title = request.form.get("title", "").strip()
            category = request.form.get("category", "").strip()
            description = request.form.get("description", "").strip()
            location = request.form.get("location", "").strip()
            item_date = request.form.get("item_date", "").strip()

            if item_type not in ("Lost", "Found"):
                flash("Please select a valid report type.", "error")
                return render_template("edit_report.html", item=item)

            if not all([title, category, description, location, item_date]):
                flash("Please complete all required fields.", "error")
                return render_template("edit_report.html", item=item)

            if len(title) > 150 or len(category) > 100:
                flash("Title or category is too long.", "error")
                return render_template("edit_report.html", item=item)

            if len(description) > 2000 or len(location) > 200:
                flash("Description or location is too long.", "error")
                return render_template("edit_report.html", item=item)

            from datetime import date

            try:
                selected_date = date.fromisoformat(item_date)
                if selected_date > date.today():
                    flash("Date cannot be in the future.", "error")
                    return render_template("edit_report.html", item=item)
            except ValueError:
                flash("Please enter a valid date.", "error")
                return render_template("edit_report.html", item=item)

            old_image_path = item["image"]
            image_path = old_image_path

            uploaded_file = request.files.get("item_image")
            remove_image = request.form.get("remove_image") == "yes"

            if uploaded_file and uploaded_file.filename:
                from pathlib import Path
                from uuid import uuid4

                file_data = uploaded_file.read(5 * 1024 * 1024 + 1)

                if len(file_data) > 5 * 1024 * 1024:
                    flash("Image must be smaller than 5 MB.", "error")
                    return render_template("edit_report.html", item=item)

                valid_signatures = {
                    "image/png": file_data.startswith(b"\x89PNG\r\n\x1a\n"),
                    "image/jpeg": file_data.startswith(b"\xff\xd8\xff"),
                    "image/webp": (
                        file_data.startswith(b"RIFF")
                        and file_data[8:12] == b"WEBP"
                    )
                }

                if not any(valid_signatures.values()):
                    flash("Please upload a valid PNG, JPG, or WEBP image.", "error")
                    return render_template("edit_report.html", item=item)

                upload_folder = (
                    Path(__file__).resolve().parent / "static" / "uploads"
                )
                upload_folder.mkdir(parents=True, exist_ok=True)

                extension = {
                    "image/png": ".png",
                    "image/jpeg": ".jpg",
                    "image/webp": ".webp"
                }

                mime_type = next(
                    mime for mime, valid in valid_signatures.items() if valid
                )

                filename = f"{uuid4().hex}{extension[mime_type]}"
                new_file = upload_folder / filename
                new_file.write_bytes(file_data)

                new_image_path = new_file
                image_path = f"uploads/{filename}"

            elif remove_image:
                image_path = None

            connection.execute(
                """
                UPDATE items
                SET title = ?,
                    category = ?,
                    description = ?,
                    location = ?,
                    item_date = ?,
                    item_type = ?,
                    image = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    title, category, description, location,
                    item_date, item_type, image_path,
                    item_id, user_id
                )
            )

            connection.execute(
                """
                INSERT INTO activity_logs (user_id, action)
                VALUES (?, ?)
                """,
                (user_id, f"Edited report: {title}")
            )

            connection.commit()

            # Remove the previous photo only after the database update succeeds.
            if old_image_path and old_image_path != image_path:
                from pathlib import Path

                upload_folder = (
                    Path(__file__).resolve().parent / "static" / "uploads"
                )
                old_file = (upload_folder / Path(old_image_path).name).resolve()

                if old_file.parent == upload_folder.resolve() and old_file.is_file():
                    old_file.unlink()

            flash("Your report has been updated successfully!", "success")
            return redirect(url_for("main.dashboard"))

        return render_template("edit_report.html", item=item)

    except Exception:
        connection.rollback()

        if new_image_path and new_image_path.exists():
            new_image_path.unlink()

        flash("Something went wrong while updating your report.", "error")
        return redirect(url_for("main.dashboard"))

    finally:
        connection.close()



# ==============================
# SUBMIT A CLAIM
# ==============================

@main.route("/claim/<int:item_id>", methods=["POST"])
@login_required
def submit_claim(item_id):

    message = request.form.get("message", "").strip()
    user_id = session["user_id"]

    if not message:
        flash("Please explain why you are claiming this item.", "error")
        return redirect(url_for("main.browse_items"))

    if len(message) > 1000:
        flash("Your claim message is too long.", "error")
        return redirect(url_for("main.browse_items"))

    connection = get_db_connection()

    try:
        item = connection.execute(
            """
            SELECT * FROM items
            WHERE id = ? AND LOWER(item_type) = 'found'
            """,
            (item_id,)
        ).fetchone()

        if not item:
            flash("This found item report does not exist.", "error")
            return redirect(url_for("main.browse_items"))

        if item["user_id"] == user_id:
            flash("You cannot claim your own report.", "error")
            return redirect(url_for("main.browse_items"))

        if item["status"] == "Resolved":
            flash("This item has already been resolved.", "error")
            return redirect(url_for("main.browse_items"))

        existing_claim = connection.execute(
            """
            SELECT id FROM claims
            WHERE item_id = ? AND user_id = ?
            AND status = 'Pending'
            """,
            (item_id, user_id)
        ).fetchone()

        if existing_claim:
            flash("You already have a pending claim for this item.", "error")
            return redirect(url_for("main.browse_items"))

        connection.execute(
            """
            INSERT INTO claims (item_id, user_id, message)
            VALUES (?, ?, ?)
            """,
            (item_id, user_id, message)
        )

        create_notification(
            connection,
            item["user_id"],
            f"Someone submitted a claim for your item: {item['title']}",
            "/received-claims"
        )

        connection.execute(
            """
            INSERT INTO activity_logs (user_id, action)
            VALUES (?, ?)
            """,
            (user_id, f"Submitted a claim for item: {item['title']}")
        )

        connection.commit()
        flash("Your claim was submitted successfully!", "success")

    except Exception:
        connection.rollback()
        flash("Could not submit your claim. Please try again.", "error")

    finally:
        connection.close()

    return redirect(url_for("main.browse_items"))


# ==============================
# BROWSE ITEMS
# ==============================

@main.route("/browse")
@login_required
def browse_items():

    search = request.args.get("search", "").strip()
    item_type = request.args.get("type", "").strip().title()

    connection = get_db_connection()

    query = """
        SELECT items.*, users.name AS reporter_name
        FROM items
        JOIN users ON items.user_id = users.id
        WHERE 1=1
    """

    parameters = []

    if search:
        query += """
            AND (
                items.title LIKE ?
                OR items.category LIKE ?
                OR items.location LIKE ?
            )
        """

        search_value = f"%{search}%"
        parameters.extend([search_value, search_value, search_value])

    if item_type in {"Lost", "Found"}:
        query += " AND items.item_type = ?"
        parameters.append(item_type)

    query += " ORDER BY items.created_at DESC"

    items = connection.execute(query, parameters).fetchall()

    connection.close()

    return render_template(
        "browse.html",
        items=items,
        search=search,
        selected_type=item_type
    )


# ==============================
# USER LOGOUT
# ==============================

@main.route("/logout")
def logout():

    if "user_id" in session:
        record_activity(session["user_id"], "Logged out")

    session.clear()

    flash("You have been logged out.", "success")
    return redirect(url_for("main.home"))


# ==============================
# NOTIFICATION CENTER
# ==============================

@main.route("/notifications")
@login_required
def notifications():
    user_id = session["user_id"]
    connection = get_db_connection()

    try:
        notification_rows = connection.execute(
            """
            SELECT * FROM notifications
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (user_id,)
        ).fetchall()

        unread_count = connection.execute(
            """
            SELECT COUNT(*) FROM notifications
            WHERE user_id = ? AND is_read = 0
            """,
            (user_id,)
        ).fetchone()[0]

    finally:
        connection.close()

    return render_template(
        "notifications.html",
        notifications=notification_rows,
        unread_count=unread_count
    )


@main.route("/notifications/<int:notification_id>/read", methods=["POST"])
@login_required
def mark_notification_read(notification_id):
    user_id = session["user_id"]
    connection = get_db_connection()

    try:
        notification = connection.execute(
            """
            SELECT link FROM notifications
            WHERE id = ? AND user_id = ?
            """,
            (notification_id, user_id)
        ).fetchone()

        if notification:
            connection.execute(
                """
                UPDATE notifications SET is_read = 1
                WHERE id = ? AND user_id = ?
                """,
                (notification_id, user_id)
            )
            connection.commit()

        allowed_links = {
            "/notifications",
            "/received-claims",
            "/my-claims"
        }

        destination = (
            notification["link"]
            if notification and notification["link"] in allowed_links
            else "/notifications"
        )

        return redirect(destination)

    except Exception:
        connection.rollback()
        flash("Could not open this notification.", "error")
        return redirect(url_for("main.notifications"))

    finally:
        connection.close()


# ==============================
# MY CLAIMS
# ==============================

@main.route("/my-claims")
@login_required
def my_claims():

    user_id = session["user_id"]

    connection = get_db_connection()

    claims = connection.execute(
        """
        SELECT
            claims.id,
            claims.message,
            claims.status,
            claims.created_at,
            items.title AS item_title,
            items.category,
            items.location,
            items.item_date,
            items.item_type,
            users.name AS reporter_name
        FROM claims
        JOIN items ON claims.item_id = items.id
        JOIN users ON items.user_id = users.id
        WHERE claims.user_id = ?
        ORDER BY claims.created_at DESC
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "my_claims.html",
        claims=claims
    )


# ==============================
# RECEIVED CLAIMS
# ==============================

@main.route("/received-claims")
@login_required
def received_claims():

    user_id = session["user_id"]

    connection = get_db_connection()

    claims = connection.execute(
        """
        SELECT
            claims.id,
            claims.message,
            claims.status,
            claims.created_at,
            items.id AS item_id,
            items.title AS item_title,
            items.category,
            items.location,
            users.name AS claimant_name,
            users.email AS claimant_email
        FROM claims
        JOIN items ON claims.item_id = items.id
        JOIN users ON claims.user_id = users.id
        WHERE items.user_id = ?
        ORDER BY claims.created_at DESC
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "received_claims.html",
        claims=claims
    )


# ==============================
# APPROVE OR REJECT A CLAIM
# ==============================

@main.route("/claim/<int:claim_id>/decision", methods=["POST"])
@login_required
def decide_claim(claim_id):

    decision = request.form.get("decision", "").strip()
    user_id = session["user_id"]

    if decision not in {"Approved", "Rejected"}:
        flash("Invalid claim decision.", "error")
        return redirect(url_for("main.received_claims"))

    connection = get_db_connection()

    try:
        claim = connection.execute(
            """
            SELECT claims.*, items.user_id AS reporter_id,
                   items.id AS item_id, items.title AS item_title
            FROM claims
            JOIN items ON claims.item_id = items.id
            WHERE claims.id = ?
            """,
            (claim_id,)
        ).fetchone()

        if not claim or claim["reporter_id"] != user_id:
            flash("You are not authorized to decide this claim.", "error")

        elif claim["status"] != "Pending":
            flash("This claim has already been reviewed.", "error")

        else:
            if decision == "Approved":
                other_claimants = connection.execute(
                    """
                    SELECT user_id FROM claims
                    WHERE item_id = ? AND id != ? AND status = 'Pending'
                    """,
                    (claim["item_id"], claim_id)
                ).fetchall()

                connection.execute(
                    "UPDATE claims SET status = 'Approved' WHERE id = ?",
                    (claim_id,)
                )

                connection.execute(
                    """
                    UPDATE claims SET status = 'Rejected'
                    WHERE item_id = ? AND id != ? AND status = 'Pending'
                    """,
                    (claim["item_id"], claim_id)
                )

                connection.execute(
                    "UPDATE items SET status = 'Resolved' WHERE id = ?",
                    (claim["item_id"],)
                )

                create_notification(
                    connection,
                    claim["user_id"],
                    f"Your claim for '{claim['item_title']}' has been approved.",
                    "/my-claims"
                )

                for other in other_claimants:
                    create_notification(
                        connection,
                        other["user_id"],
                        f"Your claim for '{claim['item_title']}' was not approved because another claim was accepted.",
                        "/my-claims"
                    )

            else:
                connection.execute(
                    "UPDATE claims SET status = 'Rejected' WHERE id = ?",
                    (claim_id,)
                )

                create_notification(
                    connection,
                    claim["user_id"],
                    f"Your claim for '{claim['item_title']}' has been rejected.",
                    "/my-claims"
                )

            connection.execute(
                """
                INSERT INTO activity_logs (user_id, action)
                VALUES (?, ?)
                """,
                (user_id, f"{decision} claim for item: {claim['item_title']}")
            )

            connection.commit()
            flash(f"Claim {decision.lower()} successfully!", "success")

    except Exception:
        connection.rollback()
        flash("Could not process the claim. Please try again.", "error")

    finally:
        connection.close()

    return redirect(url_for("main.received_claims"))


# ==============================
# ADMIN DASHBOARD & ANALYTICS
# ==============================

@main.route("/admin")
@admin_required
def admin_dashboard():

    connection = get_db_connection()

    try:
        total_users = connection.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        total_items = connection.execute(
            "SELECT COUNT(*) FROM items"
        ).fetchone()[0]

        total_claims = connection.execute(
            "SELECT COUNT(*) FROM claims"
        ).fetchone()[0]

        pending_claims = connection.execute(
            "SELECT COUNT(*) FROM claims WHERE status = 'Pending'"
        ).fetchone()[0]

        resolved_items = connection.execute(
            "SELECT COUNT(*) FROM items WHERE status = 'Resolved'"
        ).fetchone()[0]

        open_items = connection.execute(
            "SELECT COUNT(*) FROM items WHERE status = 'Open'"
        ).fetchone()[0]

        lost_items = connection.execute(
            "SELECT COUNT(*) FROM items WHERE LOWER(item_type) = 'lost'"
        ).fetchone()[0]

        found_items = connection.execute(
            "SELECT COUNT(*) FROM items WHERE LOWER(item_type) = 'found'"
        ).fetchone()[0]

        monthly_reports = connection.execute("""
            SELECT
                strftime('%Y-%m', created_at) AS month,
                COUNT(*) AS total
            FROM items
            WHERE created_at IS NOT NULL
            GROUP BY strftime('%Y-%m', created_at)
            ORDER BY month DESC
            LIMIT 6
        """).fetchall()

        monthly_reports = list(reversed(monthly_reports))

        category_stats = connection.execute("""
            SELECT category, COUNT(*) AS total
            FROM items
            GROUP BY category
            ORDER BY total DESC
            LIMIT 6
        """).fetchall()

        report_type_stats = connection.execute("""
            SELECT item_type, COUNT(*) AS total
            FROM items
            GROUP BY item_type
            ORDER BY total DESC
        """).fetchall()

        report_status_stats = connection.execute("""
            SELECT status, COUNT(*) AS total
            FROM items
            GROUP BY status
            ORDER BY total DESC
        """).fetchall()

        claim_status_stats = connection.execute("""
            SELECT status, COUNT(*) AS total
            FROM claims
            GROUP BY status
            ORDER BY total DESC
        """).fetchall()

    finally:
        connection.close()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_items=total_items,
        total_claims=total_claims,
        pending_claims=pending_claims,
        resolved_items=resolved_items,
        open_items=open_items,
        lost_items=lost_items,
        found_items=found_items,
        monthly_reports=monthly_reports,
        category_stats=category_stats,
        report_type_stats=report_type_stats,
        report_status_stats=report_status_stats,
        claim_status_stats=claim_status_stats
    )


# ==============================
# ADMIN USER MANAGEMENT
# ==============================

@main.route("/admin/users")
@admin_required
def admin_users():

    connection = get_db_connection()

    try:
        users = connection.execute("""
            SELECT id, name, email, role, created_at
            FROM users
            ORDER BY created_at DESC
        """).fetchall()
    finally:
        connection.close()

    return render_template(
        "admin_users.html",
        users=users
    )


# ==============================
# ADMIN REPORT MANAGEMENT
# ==============================

@main.route("/admin/reports")
@admin_required
def admin_reports():

    connection = get_db_connection()

    try:
        reports = connection.execute("""
            SELECT
                items.*,
                users.name AS reporter_name,
                users.email AS reporter_email
            FROM items
            JOIN users ON items.user_id = users.id
            ORDER BY items.created_at DESC
        """).fetchall()
    finally:
        connection.close()

    return render_template(
        "admin_reports.html",
        reports=reports
    )


@main.route("/admin/reports/delete/<int:item_id>", methods=["POST"])
@admin_required
def admin_delete_report(item_id):

    connection = get_db_connection()

    try:
        item = connection.execute(
            "SELECT title FROM items WHERE id = ?",
            (item_id,)
        ).fetchone()

        if not item:
            flash("Report not found.", "error")
            return redirect(url_for("main.admin_reports"))

        connection.execute(
            "DELETE FROM claims WHERE item_id = ?",
            (item_id,)
        )

        connection.execute(
            "DELETE FROM items WHERE id = ?",
            (item_id,)
        )

        connection.execute(
            """
            INSERT INTO activity_logs (user_id, action)
            VALUES (?, ?)
            """,
            (
                session["user_id"],
                f"Deleted report: {item['title']}"
            )
        )

        connection.commit()
        flash("Report deleted successfully.", "success")

    except Exception:
        connection.rollback()
        flash("Could not delete the report.", "error")

    finally:
        connection.close()

    return redirect(url_for("main.admin_reports"))


# ==============================
# ADMIN CLAIM MONITORING
# ==============================

@main.route("/admin/claims")
@admin_required
def admin_claims():

    connection = get_db_connection()

    try:
        claims = connection.execute("""
            SELECT
                claims.*,
                items.title AS item_title,
                items.item_type AS item_type,
                claimant.name AS claimant_name,
                reporter.name AS reporter_name
            FROM claims
            JOIN items ON claims.item_id = items.id
            JOIN users AS claimant ON claims.user_id = claimant.id
            JOIN users AS reporter ON items.user_id = reporter.id
            ORDER BY claims.created_at DESC
        """).fetchall()
    finally:
        connection.close()

    return render_template(
        "admin_claims.html",
        claims=claims
    )


# ==============================
# ADMIN ACTIVITY LOGS
# ==============================

@main.route("/admin/activity-logs")
@admin_required
def admin_activity_logs():

    connection = get_db_connection()

    try:
        logs = connection.execute("""
            SELECT
                activity_logs.*,
                users.name AS user_name
            FROM activity_logs
            LEFT JOIN users ON activity_logs.user_id = users.id
            ORDER BY activity_logs.created_at DESC
        """).fetchall()
    finally:
        connection.close()

    return render_template(
        "admin_activity_logs.html",
        logs=logs
    )
