from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Auth
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='social/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    
    # Core Feed & Explore
    path('', views.feed_view, name='feed'),
    path('explore/', views.explore_view, name='explore'),
    
    # Profile
    path('user/<str:username>/', views.profile_view, name='profile'),
    
    # Actions
    path('post/<int:post_id>/like/', views.like_post, name='like-post'),
    path('post/<int:post_id>/comment/', views.comment_post, name='comment-post'),
    path('post/<int:post_id>/repost/', views.repost_post, name='repost-post'),
    path('user/<str:username>/follow/', views.follow_user, name='follow-user'),
]
