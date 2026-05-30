from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Q
from .models import Post, Comment, Profile
from .forms import UserRegisterForm, PostForm, CommentForm, UserUpdateForm, ProfileUpdateForm

def register(request):
    if request.user.is_authenticated:
        return redirect('feed')
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}! You can now log in.')
            return redirect('login')
    else:
        form = UserRegisterForm()
    return render(request, 'social/register.html', {'form': form})

@login_required
def feed_view(request):
    # Fetch posts from followed users + self
    following_profiles = request.user.profile.following.all()
    posts = Post.objects.filter(
        Q(author__profile__in=following_profiles) | Q(author=request.user)
    ).distinct().order_by('-created_at')
    
    # Forms
    post_form = PostForm()
    comment_form = CommentForm()
    
    # Suggested users (not following yet, excluding self)
    suggested_users = User.objects.exclude(id=request.user.id).exclude(
        profile__in=request.user.profile.following.all()
    )[:5]
    
    if request.method == 'POST' and 'post_submit' in request.POST:
        post_form = PostForm(request.POST, request.FILES)
        if post_form.is_valid():
            post = post_form.save(commit=False)
            post.author = request.user
            post.save()
            messages.success(request, 'Your post was created!')
            return redirect('feed')

    context = {
        'posts': posts,
        'post_form': post_form,
        'comment_form': comment_form,
        'suggested_users': suggested_users,
        'active_page': 'home',
    }
    return render(request, 'social/feed.html', context)

@login_required
def explore_view(request):
    q = request.GET.get('q', '')
    users_result = []
    
    if q:
        posts = Post.objects.filter(content__icontains=q).order_by('-created_at')
        users_result = User.objects.filter(
            Q(username__icontains=q) | Q(profile__bio__icontains=q)
        ).exclude(id=request.user.id).distinct()
    else:
        posts = Post.objects.all().order_by('-created_at')
        
    suggested_users = User.objects.exclude(id=request.user.id).exclude(
        profile__in=request.user.profile.following.all()
    ).order_by('?')[:5]
    
    comment_form = CommentForm()
    
    context = {
        'posts': posts,
        'users_result': users_result,
        'suggested_users': suggested_users,
        'query': q,
        'comment_form': comment_form,
        'active_page': 'explore',
    }
    return render(request, 'social/explore.html', context)

@login_required
def profile_view(request, username):
    user_obj = get_object_or_404(User, username=username)
    posts = user_obj.posts.all().order_by('-created_at')
    
    # Check if logged-in user is following this profile
    is_following = request.user.profile.following.filter(id=user_obj.profile.id).exists()
    
    # Profile update forms (only if viewing own profile)
    u_form = None
    p_form = None
    if user_obj == request.user:
        if request.method == 'POST' and 'profile_submit' in request.POST:
            u_form = UserUpdateForm(request.POST, instance=request.user)
            p_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)
            if u_form.is_valid() and p_form.is_valid():
                u_form.save()
                p_form.save()
                messages.success(request, 'Your profile has been updated!')
                return redirect('profile', username=request.user.username)
        else:
            u_form = UserUpdateForm(instance=request.user)
            p_form = ProfileUpdateForm(instance=request.user.profile)
            
    comment_form = CommentForm()
    
    # Count followers/following
    followers_count = user_obj.profile.followers.count()
    following_count = user_obj.profile.following.count()

    context = {
        'profile_user': user_obj,
        'posts': posts,
        'is_following': is_following,
        'u_form': u_form,
        'p_form': p_form,
        'comment_form': comment_form,
        'followers_count': followers_count,
        'following_count': following_count,
        'active_page': 'profile' if user_obj == request.user else '',
    }
    return render(request, 'social/profile.html', context)

@login_required
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if post.likes.filter(id=request.user.id).exists():
        post.likes.remove(request.user)
    else:
        post.likes.add(request.user)
    return redirect(request.META.get('HTTP_REFERER', 'feed'))

@login_required
def comment_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            messages.success(request, 'Your comment was posted!')
    return redirect(request.META.get('HTTP_REFERER', 'feed'))

@login_required
def follow_user(request, username):
    user_to_follow = get_object_or_404(User, username=username)
    if user_to_follow != request.user:
        my_profile = request.user.profile
        target_profile = user_to_follow.profile
        if my_profile.following.filter(id=target_profile.id).exists():
            my_profile.following.remove(target_profile)
            messages.info(request, f'You unfollowed {username}')
        else:
            my_profile.following.add(target_profile)
            messages.success(request, f'You followed {username}!')
    return redirect(request.META.get('HTTP_REFERER', 'profile', username=username))

@login_required
def repost_post(request, post_id):
    original_post = get_object_or_404(Post, id=post_id)
    # Direct reposts link to the original root post to avoid deep chains
    root_post = original_post.parent if original_post.parent else original_post
    
    # Toggle repost
    existing_repost = Post.objects.filter(author=request.user, parent=root_post)
    if existing_repost.exists():
        existing_repost.delete()
        messages.info(request, 'Repost removed')
    else:
        Post.objects.create(author=request.user, content='', parent=root_post)
        messages.success(request, 'Vibe reposted to your timeline!')
        
    return redirect(request.META.get('HTTP_REFERER', 'feed'))

