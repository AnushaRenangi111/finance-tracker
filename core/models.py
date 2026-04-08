from django.db import models
from django.contrib.auth.models import User


class Entry(models.Model):
    TYPE_CHOICES = [('income', 'Income'), ('spent', 'Spent')]

    user        = models.ForeignKey(User, on_delete=models.CASCADE)
    date        = models.DateField()
    description = models.CharField(max_length=255)
    amount      = models.DecimalField(max_digits=10, decimal_places=2)
    type        = models.CharField(max_length=10, choices=TYPE_CHOICES)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'date']),
        ]
