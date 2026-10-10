from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db.models import Sum, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.utils.dateparse import parse_date
from decimal import Decimal, InvalidOperation
import random

from .models import Transaction, Budget, SavingsGoal


# HOME
def home(request):
    return render(request, "home.html")


# GENERATE OTP
def generate_otp():
    return str(random.randint(100000, 999999))


# REGISTER
def register(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not username or not email or not password:
            messages.error(request, "Please fill all required fields.")
            return redirect("register")

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect("register")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return redirect("register")

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "Email already registered.")
            return redirect("register")

        otp = generate_otp()

        request.session["register_username"] = username
        request.session["register_email"] = email
        request.session["register_password"] = password
        request.session["register_otp"] = otp

        try:
            send_mail(
                subject="FinSight Email Verification OTP",
                message=(
                    f"Your FinSight verification OTP is: {otp}\n\n"
                    "This OTP is valid for your current registration session."
                ),
                from_email=None,
                recipient_list=[email],
                fail_silently=False,
            )
        except Exception as e:
            messages.error(
                request,
                f"Unable to send OTP. Please check your email configuration. {e}"
            )
            return redirect("register")

        return redirect("verify_otp")

    return render(request, "register.html")


# VERIFY REGISTRATION OTP
def verify_otp(request):
    if request.method == "POST":
        entered_otp = request.POST.get("otp", "").strip()
        saved_otp = request.session.get("register_otp")

        if not saved_otp:
            messages.error(
                request,
                "OTP session expired. Please register again."
            )
            return redirect("register")

        if entered_otp != saved_otp:
            messages.error(request, "Invalid OTP. Please try again.")
            return redirect("verify_otp")

        username = request.session.get("register_username")
        email = request.session.get("register_email")
        password = request.session.get("register_password")

        if not username or not email or not password:
            messages.error(
                request,
                "Registration session expired. Please register again."
            )
            return redirect("register")

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )

        user.is_active = True
        user.save()

        request.session.pop("register_username", None)
        request.session.pop("register_email", None)
        request.session.pop("register_password", None)
        request.session.pop("register_otp", None)

        messages.success(
            request,
            "Registration successful. You can now login."
        )
        return redirect("login")

    return render(request, "verify_otp.html")


# LOGIN
def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")

        if not email or not password:
            messages.error(
                request,
                "Please enter your email and password."
            )
            return redirect("login")

        try:
            user_object = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            messages.error(request, "Invalid email or password.")
            return redirect("login")

        user = authenticate(
            request,
            username=user_object.username,
            password=password,
        )

        if user is not None:
            if not user.is_active:
                messages.error(request, "Your account is inactive.")
                return redirect("login")

            login(request, user)
            return redirect("dashboard")

        messages.error(request, "Invalid email or password.")
        return redirect("login")

    return render(request, "login.html")


# FORGOT PASSWORD
def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()

        if not email:
            messages.error(request, "Please enter your email.")
            return redirect("forgot_password")

        try:
            User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            messages.error(
                request,
                "No account found with this email."
            )
            return redirect("forgot_password")

        otp = generate_otp()

        request.session["reset_email"] = email
        request.session["reset_otp"] = otp

        try:
            send_mail(
                subject="FinSight Password Reset OTP",
                message=(
                    f"Your FinSight password reset OTP is: {otp}\n\n"
                    "Use this OTP to reset your password."
                ),
                from_email=None,
                recipient_list=[email],
                fail_silently=False,
            )
        except Exception as e:
            messages.error(request, f"Unable to send reset OTP. {e}")
            return redirect("forgot_password")

        return redirect("verify_reset_otp")

    return render(request, "forgot_password.html")


# VERIFY RESET OTP
def verify_reset_otp(request):
    if request.method == "POST":
        entered_otp = request.POST.get("otp", "").strip()
        saved_otp = request.session.get("reset_otp")

        if not saved_otp:
            messages.error(
                request,
                "OTP session expired. Please try again."
            )
            return redirect("forgot_password")

        if entered_otp != saved_otp:
            messages.error(request, "Invalid OTP.")
            return redirect("verify_reset_otp")

        request.session["reset_verified"] = True
        return redirect("reset_password")

    return render(request, "verify_reset_otp.html")


# RESET PASSWORD
def reset_password(request):
    if not request.session.get("reset_verified"):
        messages.error(request, "Please verify the OTP first.")
        return redirect("forgot_password")

    if request.method == "POST":
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not password:
            messages.error(request, "Password cannot be empty.")
            return redirect("reset_password")

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect("reset_password")

        email = request.session.get("reset_email")

        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            messages.error(request, "Account not found.")
            return redirect("forgot_password")

        user.set_password(password)
        user.is_active = True
        user.save()

        request.session.pop("reset_email", None)
        request.session.pop("reset_otp", None)
        request.session.pop("reset_verified", None)

        messages.success(
            request,
            "Password reset successfully. Please login."
        )
        return redirect("login")

    return render(request, "reset_password.html")


# DASHBOARD
@login_required
def dashboard(request):
    user = request.user

    all_transactions = Transaction.objects.filter(user=user)
    transactions = all_transactions

    # SEARCH
    search = request.GET.get("search", "").strip()

    if search:
        transactions = transactions.filter(
            Q(description__icontains=search)
            | Q(category__icontains=search)
        )

    # TYPE FILTER
    transaction_type = request.GET.get("type", "").strip()

    if transaction_type:
        transactions = transactions.filter(
            transaction_type=transaction_type
        )

    # CATEGORY FILTER
    category = request.GET.get("category", "").strip()

    if category:
        transactions = transactions.filter(category=category)

    # DATE FILTER
    date_filter = request.GET.get("date", "").strip()

    if date_filter:
        try:
            transactions = transactions.filter(date=date_filter)
        except Exception:
            pass

    transactions = transactions.order_by("-date", "-created_at")

    # TOTAL INCOME AND EXPENSES
    total_income = (
        all_transactions
        .filter(transaction_type="income")
        .aggregate(total=Sum("amount"))["total"]
        or Decimal("0")
    )

    total_expense = (
        all_transactions
        .filter(transaction_type="expense")
        .aggregate(total=Sum("amount"))["total"]
        or Decimal("0")
    )

    balance = total_income - total_expense

    # MONTHLY ANALYTICS
    monthly_income = (
        all_transactions
        .filter(transaction_type="income")
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    monthly_expense = (
        all_transactions
        .filter(transaction_type="expense")
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    monthly_data = {}

    for item in monthly_income:
        if item["month"]:
            key = item["month"].strftime("%Y-%m")

            if key not in monthly_data:
                monthly_data[key] = {
                    "income": 0,
                    "expense": 0,
                    "savings": 0,
                }

            monthly_data[key]["income"] = float(item["total"] or 0)

    for item in monthly_expense:
        if item["month"]:
            key = item["month"].strftime("%Y-%m")

            if key not in monthly_data:
                monthly_data[key] = {
                    "income": 0,
                    "expense": 0,
                    "savings": 0,
                }

            monthly_data[key]["expense"] = float(item["total"] or 0)

    for key in monthly_data:
        monthly_data[key]["savings"] = (
            monthly_data[key]["income"]
            - monthly_data[key]["expense"]
        )

    # CATEGORY EXPENSES
    category_expenses = (
        all_transactions
        .filter(transaction_type="expense")
        .values("category")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )

    category_data = []
    category_display_map = dict(Transaction.CATEGORY_CHOICES)

    for item in category_expenses:
        category_data.append({
            "category": category_display_map.get(
                item["category"],
                item["category"].title(),
            ),
            "amount": float(item["total"] or 0),
        })

    # SAVINGS RATE
    if total_income > 0:
        savings_rate = balance / total_income * Decimal("100")
    else:
        savings_rate = Decimal("0")

    # HIGHEST EXPENSE CATEGORY
    if category_data:
        highest_expense_category = category_data[0]["category"]
    else:
        highest_expense_category = "No expenses yet"

    # ADVANCED METRICS
    total_transactions = all_transactions.count()

    total_income_transactions = (
        all_transactions
        .filter(transaction_type="income")
        .count()
    )

    total_expense_transactions = (
        all_transactions
        .filter(transaction_type="expense")
        .count()
    )

    # AVERAGE MONTHLY EXPENSE
    if monthly_data:
        total_monthly_expense = sum(
            month_data["expense"]
            for month_data in monthly_data.values()
        )

        average_monthly_expense = (
            Decimal(str(total_monthly_expense))
            / Decimal(str(len(monthly_data)))
        )
    else:
        average_monthly_expense = Decimal("0")

    # AVERAGE MONTHLY SAVINGS
    if monthly_data:
        total_monthly_savings = sum(
            month_data["savings"]
            for month_data in monthly_data.values()
        )

        average_monthly_savings = (
            Decimal(str(total_monthly_savings))
            / Decimal(str(len(monthly_data)))
        )
    else:
        average_monthly_savings = Decimal("0")

    # LARGEST EXPENSE
    largest_expense = (
        all_transactions
        .filter(transaction_type="expense")
        .order_by("-amount")
        .first()
    )

    if largest_expense:
        largest_expense_amount = largest_expense.amount
        largest_expense_category = largest_expense.get_category_display()
        largest_expense_description = (
            largest_expense.description or "No description"
        )
    else:
        largest_expense_amount = Decimal("0")
        largest_expense_category = "No expenses yet"
        largest_expense_description = "No expenses yet"

    # EXPENSE-TO-INCOME RATIO
    if total_income > 0:
        expense_to_income_ratio = (
            total_expense / total_income * Decimal("100")
        )
    else:
        expense_to_income_ratio = Decimal("0")

    # FINANCIAL HEALTH
    if total_income <= 0:
        financial_health = "Needs Attention"
        financial_health_message = (
            "Add income transactions to get a complete "
            "financial health analysis."
        )
    elif savings_rate >= 30:
        financial_health = "Excellent"
        financial_health_message = (
            "Your expenses are well controlled and you are "
            "maintaining a strong savings position."
        )
    elif savings_rate >= 20:
        financial_health = "Good"
        financial_health_message = (
            "Your financial position is healthy. Continue "
            "monitoring your expenses and maintaining your savings."
        )
    elif savings_rate >= 0:
        financial_health = "Moderate"
        financial_health_message = (
            "Your spending is taking a significant portion of "
            "your income. Consider setting a monthly spending limit."
        )
    else:
        financial_health = "Needs Attention"
        financial_health_message = (
            "Your expenses are very high compared with your income. "
            "Consider reviewing your spending."
        )

    # SMART INSIGHTS
    smart_insights = []

    if total_income <= 0:
        smart_insights.append({
            "icon": "📊",
            "title": "Start Tracking",
            "message": (
                "Add your income and expense transactions so FinSight "
                "can generate personalized insights."
            ),
            "type": "info",
        })
    else:
        if savings_rate >= 30:
            smart_insights.append({
                "icon": "💰",
                "title": "Strong Savings",
                "message": (
                    f"You're currently saving {float(savings_rate):.1f}% "
                    "of your income. That's a strong savings position."
                ),
                "type": "success",
            })
        elif savings_rate >= 20:
            smart_insights.append({
                "icon": "👍",
                "title": "Healthy Savings",
                "message": (
                    f"You're saving {float(savings_rate):.1f}% of your "
                    "income. Keep maintaining your savings habits."
                ),
                "type": "success",
            })
        elif savings_rate >= 0:
            smart_insights.append({
                "icon": "🎯",
                "title": "Improve Savings",
                "message": (
                    f"Your current savings rate is {float(savings_rate):.1f}%. "
                    "Try reducing unnecessary expenses to increase your savings."
                ),
                "type": "warning",
            })
        else:
            smart_insights.append({
                "icon": "⚠️",
                "title": "Spending More Than Income",
                "message": (
                    "Your expenses are currently higher than your recorded "
                    "income. Review your spending as soon as possible."
                ),
                "type": "danger",
            })

        # TOP SPENDING CATEGORY
        if category_data and total_expense > 0:
            top_category = category_data[0]["category"]
            top_amount = Decimal(str(category_data[0]["amount"]))

            category_percentage = (
                top_amount / total_expense * Decimal("100")
            )

            smart_insights.append({
                "icon": "🔎",
                "title": "Top Spending Category",
                "message": (
                    f"{top_category} is your highest expense category, "
                    f"accounting for approximately "
                    f"{float(category_percentage):.1f}% "
                    "of your total expenses."
                ),
                "type": "info",
            })

        # EXPENSE RATIO
        if expense_to_income_ratio >= 90:
            smart_insights.append({
                "icon": "🚨",
                "title": "High Expense Ratio",
                "message": (
                    f"Your expenses are using "
                    f"{float(expense_to_income_ratio):.1f}% of your income. "
                    "Consider reviewing your largest spending areas."
                ),
                "type": "danger",
            })
        elif expense_to_income_ratio >= 70:
            smart_insights.append({
                "icon": "⚠️",
                "title": "Watch Your Spending",
                "message": (
                    f"You're using {float(expense_to_income_ratio):.1f}% "
                    "of your income for expenses. There may be "
                    "opportunities to reduce spending."
                ),
                "type": "warning",
            })
        elif expense_to_income_ratio < 50:
            smart_insights.append({
                "icon": "🌟",
                "title": "Expenses Under Control",
                "message": (
                    f"Only {float(expense_to_income_ratio):.1f}% of your "
                    "income is currently going toward expenses. "
                    "Your spending is well controlled."
                ),
                "type": "success",
            })

        # LARGEST EXPENSE INSIGHT
        if largest_expense:
            smart_insights.append({
                "icon": "💸",
                "title": "Largest Expense",
                "message": (
                    f"Your largest single expense is "
                    f"₹{largest_expense_amount:,.2f} "
                    f"under {largest_expense_category}."
                ),
                "type": "info",
            })

        # AVERAGE SAVINGS INSIGHT
        if average_monthly_savings > 0:
            smart_insights.append({
                "icon": "📈",
                "title": "Positive Monthly Savings",
                "message": (
                    f"Your average monthly savings are "
                    f"₹{average_monthly_savings:,.2f}. "
                    "Continue maintaining your current saving habits."
                ),
                "type": "success",
            })
        elif average_monthly_savings < 0:
            smart_insights.append({
                "icon": "📉",
                "title": "Negative Monthly Savings",
                "message": (
                    "Your average monthly savings are currently negative. "
                    "Review your expenses and look for areas where you "
                    "can reduce spending."
                ),
                "type": "danger",
            })

        # FINANCIAL HEALTH INSIGHT
        if financial_health == "Excellent":
            smart_insights.append({
                "icon": "❤️",
                "title": "Excellent Financial Health",
                "message": (
                    "Your current income and expense pattern indicates "
                    "a strong financial position."
                ),
                "type": "success",
            })
        elif financial_health == "Good":
            smart_insights.append({
                "icon": "💚",
                "title": "Good Financial Health",
                "message": (
                    "Your finances are in a healthy position. "
                    "Continue monitoring your spending."
                ),
                "type": "success",
            })
        elif financial_health == "Moderate":
            smart_insights.append({
                "icon": "🟡",
                "title": "Moderate Financial Health",
                "message": (
                    "Your spending is taking a significant portion of "
                    "your income. Consider setting a monthly spending limit."
                ),
                "type": "warning",
            })
        else:
            smart_insights.append({
                "icon": "🔴",
                "title": "Financial Health Needs Attention",
                "message": (
                    "Your expenses are very high compared with your income. "
                    "Prioritize essential expenses and review unnecessary spending."
                ),
                "type": "danger",
            })

    smart_insights = smart_insights[:6]

    # BUDGET BACKEND
    today = timezone.localdate()
    current_month = today.month
    current_year = today.year

    current_budgets = Budget.objects.filter(
        user=user,
        month=current_month,
        year=current_year,
    )

    budget_data = []
    budget_category_map = dict(Budget.CATEGORY_CHOICES)

    for budget in current_budgets:
        if budget.category == "overall":
            spent = (
                all_transactions
                .filter(
                    transaction_type="expense",
                    date__year=current_year,
                    date__month=current_month,
                )
                .aggregate(total=Sum("amount"))["total"]
                or Decimal("0")
            )
        else:
            spent = (
                all_transactions
                .filter(
                    transaction_type="expense",
                    category=budget.category,
                    date__year=current_year,
                    date__month=current_month,
                )
                .aggregate(total=Sum("amount"))["total"]
                or Decimal("0")
            )

        budget_amount = budget.amount
        remaining = budget_amount - spent

        if budget_amount > 0:
            percentage_used = spent / budget_amount * Decimal("100")
        else:
            percentage_used = Decimal("0")

        if percentage_used >= 100:
            budget_status = "over"
        elif percentage_used >= 80:
            budget_status = "warning"
        else:
            budget_status = "safe"

        budget_data.append({
            "id": budget.id,
            "category": budget.category,
            "category_display": budget_category_map.get(
                budget.category,
                budget.category.title(),
            ),
            "amount": float(budget_amount),
            "spent": float(spent),
            "remaining": float(remaining),
            "percentage": min(float(percentage_used), 100),
            "actual_percentage": float(percentage_used),
            "status": budget_status,
            "month": budget.month,
            "year": budget.year,
        })

    total_budget = sum(
        (Decimal(str(item["amount"])) for item in budget_data),
        Decimal("0.00"),
    )

    total_budget_spent = sum(
        (Decimal(str(item["spent"])) for item in budget_data),
        Decimal("0.00"),
    )

    total_budget_remaining = total_budget - total_budget_spent

    if total_budget > 0:
        overall_budget_percentage = (
            total_budget_spent / total_budget * Decimal("100")
        )
    else:
        overall_budget_percentage = Decimal("0")

    # BUDGET ALERTS
    budget_alerts = []

    for item in budget_data:
        if item["status"] == "over":
            budget_alerts.append({
                "icon": "🔴",
                "title": f"{item['category_display']} Budget Exceeded",
                "message": (
                    f"You have spent ₹{item['spent']:,.2f} "
                    f"against a budget of ₹{item['amount']:,.2f}."
                ),
                "type": "danger",
            })
        elif item["status"] == "warning":
            budget_alerts.append({
                "icon": "🟡",
                "title": f"{item['category_display']} Budget Warning",
                "message": (
                    f"You have used {item['actual_percentage']:.1f}% "
                    "of this budget."
                ),
                "type": "warning",
            })

    # SAVINGS GOALS
    savings_goals = SavingsGoal.objects.filter(user=user)

    total_goal_target = sum(
        (goal.target_amount for goal in savings_goals),
        Decimal("0.00"),
    )

    total_saved_towards_goals = sum(
        (goal.saved_amount for goal in savings_goals),
        Decimal("0.00"),
    )

    # DASHBOARD CONTEXT
    context = {
        "transactions": transactions,
        "total_income": total_income,
        "total_expense": total_expense,
        "balance": balance,
        "monthly_data": monthly_data,
        "category_data": category_data,
        "savings_rate": round(float(savings_rate), 2),
        "highest_expense_category": highest_expense_category,
        "total_transactions": total_transactions,
        "total_income_transactions": total_income_transactions,
        "total_expense_transactions": total_expense_transactions,
        "average_monthly_expense": average_monthly_expense,
        "average_monthly_savings": average_monthly_savings,
        "largest_expense_amount": largest_expense_amount,
        "largest_expense_category": largest_expense_category,
        "largest_expense_description": largest_expense_description,
        "expense_to_income_ratio": round(
            float(expense_to_income_ratio),
            2,
        ),
        "financial_health": financial_health,
        "financial_health_message": financial_health_message,
        "smart_insights": smart_insights,
        "budget_data": budget_data,
        "budget_alerts": budget_alerts,
        "total_budget": total_budget,
        "total_budget_spent": total_budget_spent,
        "total_budget_remaining": total_budget_remaining,
        "overall_budget_percentage": round(
            float(overall_budget_percentage),
            2,
        ),
        "current_month": current_month,
        "current_year": current_year,
        "budget_categories": Budget.CATEGORY_CHOICES,
        "savings_goals": savings_goals,
        "total_goal_target": total_goal_target,
        "total_saved_towards_goals": total_saved_towards_goals,
    }

    return render(request, "dashboard.html", context)


# ADD TRANSACTION
@login_required
def add_transaction(request):
    if request.method == "POST":
        transaction_type = request.POST.get("transaction_type")
        amount = request.POST.get("amount")
        category = request.POST.get("category")
        description = request.POST.get("description", "").strip()
        date = request.POST.get("date")

        if not transaction_type or not amount or not category or not date:
            messages.error(
                request,
                "Please fill all required transaction fields.",
            )
            return redirect("dashboard")

        try:
            amount = Decimal(amount)

            if not amount.is_finite() or amount <= 0:
                raise ValueError
        except (InvalidOperation, ValueError):
            messages.error(
                request,
                "Please enter a valid positive amount.",
            )
            return redirect("dashboard")

        Transaction.objects.create(
            user=request.user,
            transaction_type=transaction_type,
            amount=amount,
            category=category,
            description=description,
            date=date,
        )

        messages.success(request, "Transaction added successfully.")
        return redirect("dashboard")

    return redirect("dashboard")


# EDIT TRANSACTION
@login_required
def edit_transaction(request, transaction_id):
    transaction = get_object_or_404(
        Transaction,
        id=transaction_id,
        user=request.user,
    )

    if request.method == "POST":
        transaction_type = request.POST.get("transaction_type")
        amount = request.POST.get("amount")
        category = request.POST.get("category")
        description = request.POST.get("description", "").strip()
        date = request.POST.get("date")

        try:
            amount = Decimal(amount)

            if not amount.is_finite() or amount <= 0:
                raise ValueError
        except (InvalidOperation, ValueError):
            messages.error(
                request,
                "Please enter a valid positive amount.",
            )
            return redirect(
                "edit_transaction",
                transaction_id=transaction.id,
            )

        transaction.transaction_type = transaction_type
        transaction.amount = amount
        transaction.category = category
        transaction.description = description
        transaction.date = date
        transaction.save()

        messages.success(request, "Transaction updated successfully.")
        return redirect("dashboard")

    return render(
        request,
        "edit_transaction.html",
        {"transaction": transaction},
    )


# DELETE TRANSACTION
@login_required
def delete_transaction(request, transaction_id):
    transaction = get_object_or_404(
        Transaction,
        id=transaction_id,
        user=request.user,
    )

    transaction.delete()
    messages.success(request, "Transaction deleted successfully.")

    return redirect("dashboard")


# ADD OR UPDATE BUDGET
@login_required
def add_budget(request):
    if request.method != "POST":
        return redirect("dashboard")

    category = request.POST.get("category", "").strip()
    amount = request.POST.get("amount", "").strip()
    month = request.POST.get("month", "").strip()
    year = request.POST.get("year", "").strip()

    if not category or not amount or not month or not year:
        messages.error(request, "Please fill all budget fields.")
        return redirect("dashboard")

    try:
        amount = Decimal(amount)
        month = int(month)
        year = int(year)

        if not amount.is_finite() or amount <= 0:
            raise ValueError

        if month < 1 or month > 12:
            raise ValueError

        if year < 2020 or year > 2100:
            raise ValueError

        valid_categories = dict(Budget.CATEGORY_CHOICES)

        if category not in valid_categories:
            raise ValueError

    except (InvalidOperation, ValueError):
        messages.error(request, "Please enter valid budget details.")
        return redirect("dashboard")

    budget, created = Budget.objects.update_or_create(
        user=request.user,
        category=category,
        month=month,
        year=year,
        defaults={"amount": amount},
    )

    if created:
        messages.success(request, "Budget created successfully.")
    else:
        messages.success(request, "Budget updated successfully.")

    return redirect("dashboard")


# DELETE BUDGET
@login_required
def delete_budget(request, budget_id):
    budget = get_object_or_404(
        Budget,
        id=budget_id,
        user=request.user,
    )

    budget.delete()
    messages.success(request, "Budget deleted successfully.")

    return redirect("dashboard")


# ADD SAVINGS GOAL
@login_required
def add_savings_goal(request):
    if request.method != "POST":
        return redirect("dashboard")

    title = request.POST.get("title", "").strip()
    target_amount_raw = request.POST.get("target_amount", "").strip()
    saved_amount_raw = request.POST.get("saved_amount", "0").strip()
    target_date_raw = request.POST.get("target_date", "").strip()

    if not title:
        messages.error(request, "Please enter a goal name.")
        return redirect("dashboard")

    try:
        target_amount = Decimal(target_amount_raw)
        saved_amount = Decimal(saved_amount_raw or "0")

        if not target_amount.is_finite() or not saved_amount.is_finite():
            raise InvalidOperation

        if target_amount <= 0 or saved_amount < 0:
            messages.error(
                request,
                "Target must be positive and saved amount cannot be negative.",
            )
            return redirect("dashboard")

        if saved_amount > target_amount:
            messages.error(
                request,
                "Saved amount cannot exceed the target amount.",
            )
            return redirect("dashboard")

    except (InvalidOperation, ValueError):
        messages.error(request, "Please enter valid amounts.")
        return redirect("dashboard")

    target_date = None

    if target_date_raw:
        target_date = parse_date(target_date_raw)

        if target_date is None:
            messages.error(request, "Please enter a valid target date.")
            return redirect("dashboard")

    SavingsGoal.objects.create(
        user=request.user,
        title=title,
        target_amount=target_amount,
        saved_amount=saved_amount,
        target_date=target_date,
    )

    messages.success(request, "Savings goal created successfully!")
    return redirect("dashboard")


# UPDATE SAVINGS GOAL PROGRESS
@login_required
def update_savings_goal(request, goal_id):
    goal = get_object_or_404(
        SavingsGoal,
        id=goal_id,
        user=request.user,
    )

    if request.method != "POST":
        return redirect("dashboard")

    saved_amount_raw = request.POST.get("saved_amount", "").strip()

    try:
        saved_amount = Decimal(saved_amount_raw)

        if not saved_amount.is_finite():
            raise InvalidOperation

        if saved_amount < 0 or saved_amount > goal.target_amount:
            messages.error(
                request,
                "Saved amount must be between zero and the target amount.",
            )
            return redirect("dashboard")

    except (InvalidOperation, ValueError):
        messages.error(request, "Please enter a valid saved amount.")
        return redirect("dashboard")

    goal.saved_amount = saved_amount
    goal.save(update_fields=["saved_amount"])

    messages.success(request, "Savings progress updated successfully!")
    return redirect("dashboard")


# DELETE SAVINGS GOAL
@login_required
def delete_savings_goal(request, goal_id):
    if request.method != "POST":
        return redirect("dashboard")

    goal = get_object_or_404(
        SavingsGoal,
        id=goal_id,
        user=request.user,
    )

    goal.delete()
    messages.success(request, "Savings goal deleted successfully!")

    return redirect("dashboard")


# LOGOUT
@login_required
def logout_view(request):
    logout(request)
    return redirect("login")