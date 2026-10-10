
from django.db import models
from django.contrib.auth.models import User


class Transaction(models.Model):

    TRANSACTION_TYPES = (
        ('income', 'Income'),
        ('expense', 'Expense'),
    )

    CATEGORY_CHOICES = (
        ('salary', 'Salary'),
        ('freelance', 'Freelance'),
        ('business', 'Business'),
        ('food', 'Food'),
        ('shopping', 'Shopping'),
        ('transport', 'Transport'),
        ('bills', 'Bills'),
        ('education', 'Education'),
        ('health', 'Health'),
        ('entertainment', 'Entertainment'),
        ('other', 'Other'),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='transactions'
    )

    transaction_type = models.CharField(
        max_length=10,
        choices=TRANSACTION_TYPES
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES
    )

    description = models.CharField(
        max_length=255,
        blank=True
    )

    date = models.DateField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"{self.transaction_type} - "
            f"₹{self.amount}"
        )


class Budget(models.Model):

    CATEGORY_CHOICES = (
        ('overall', 'Overall'),
        ('food', 'Food'),
        ('shopping', 'Shopping'),
        ('transport', 'Transport'),
        ('bills', 'Bills'),
        ('education', 'Education'),
        ('health', 'Health'),
        ('entertainment', 'Entertainment'),
        ('other', 'Other'),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='budgets'
    )

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    month = models.PositiveIntegerField()

    year = models.PositiveIntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=[
                    'user',
                    'category',
                    'month',
                    'year'
                ],
                name='unique_user_category_month_year'
            )
        ]

        ordering = [
            '-year',
            '-month',
            'category'
        ]

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"{self.category} - "
            f"{self.month}/{self.year} - "
            f"₹{self.amount}"
        )


class SavingsGoal(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='savings_goals'
    )

    title = models.CharField(max_length=150)

    target_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    saved_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    target_date = models.DateField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['target_date', '-created_at']

    @property
    def remaining_amount(self):
        return max(
            self.target_amount - self.saved_amount,
            0
        )

    @property
    def progress_percentage(self):
        if self.target_amount <= 0:
            return 0

        percentage = (
            self.saved_amount / self.target_amount
        ) * 100

        return round(min(float(percentage), 100), 2)

    @property
    def is_completed(self):
        return self.saved_amount >= self.target_amount

    def __str__(self):
        return (
            f"{self.title} - "
            f"{self.user.username} - "
            f"₹{self.target_amount}"
        )
