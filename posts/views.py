from django.shortcuts import render
from django.http import JsonResponse, Http404 # 추가
from django.shortcuts import get_object_or_404 # 추가
from django.views.decorators.http import require_http_methods
from django.core.files.storage import default_storage # 추기 - S3 업로드 관련
from django.conf import settings # 추가 - S3 업로드 관련
import boto3 # 추가 - S3 업로드 관련
from drf_yasg.utils import swagger_auto_schema # 추가 - Swagger UI 관련
from drf_yasg import openapi # 추가 - Swagger UI 관련

from .models import *
from .serializers import PostSerializer, CommentSerializer, ImageSerializer ### DRF 관련 import - APIView 사용
from config.permissions import *
import json
import os # s3 과제
import uuid # s3 과제
from rest_framework.parsers import MultiPartParser, FormParser # s3 과제 - 이미지 업로드용 parser


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticatedOrReadOnly # jwt 세션

from config.custom_exceptions import PostNotFoundException # 추가 - 커스텀 예외처리 실습용

# Create your views here.

def hello_world(request):
    if request.method == "GET":
        return JsonResponse({
            'status' : 200,
            'data' : "Hello likelion-14th!"
        })
    
def index(request):
    return render(request, 'index.html')

### DFR API
class PostList(APIView):
    permission_classes = [IsAvailableTime, IsOwnerOrReadOnly]

    # 게시글 생성
    @swagger_auto_schema(
            operation_summary="게시글 생성",
            operation_description="새로운 게시글을 생성합니다.",
            request_body=PostSerializer,  # 요청 데이터의 스키마 정의
            responses={201: PostSerializer, 400: "잘못된 요청"},  # 응답 데이터의 스키마 정의
    )
    def post(self, request, format=None):
        serializer = PostSerializer(data=request.data)
        if serializer.is_valid(raise_exception=True): # 예외처리 세션 - 중복된 게시글 제목 예외처리
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        # return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    # 게시글 전체 조회 
    @swagger_auto_schema(
        operation_summary="게시글 목록 조회",
        operation_description="모든 게시글을 조회합니다.",
        responses={200: PostSerializer(many=True)}
    )
    def get(self, request, format=None):
        posts = Post.objects.all()
        serializer = PostSerializer(posts, many=True)
        return Response(serializer.data)
    
class PostDetail(APIView):
    permission_classes = [IsAvailableTime, IsOwnerOrReadOnly]

    @swagger_auto_schema(
        operation_summary="게시글 단일 조회",
        operation_description="post_id에 해당하는 게시글 1개를 조회합니다.",
        responses={200: PostSerializer, 404: "게시글을 찾을 수 없음"}
    ) # 스웨거 과제
    def get(self, request, post_id):
        post = get_object_or_404(Post, id=post_id)
        serializer = PostSerializer(post)
        return Response(serializer.data)
    
    @swagger_auto_schema(
        operation_summary="게시글 수정",
        operation_description="post_id에 해당하는 게시글을 수정합니다.",
        request_body=PostSerializer,
        responses={200: PostSerializer, 400: "잘못된 요청", 404: "게시글을 찾을 수 없음"}
    ) # 스웨거 과제
    def put(self, request, post_id):
        post = get_object_or_404(Post, id=post_id)
        serializer = PostSerializer(post, data=request.data)
        if serializer.is_valid(): 
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        operation_summary="게시글 삭제",
        operation_description="post_id에 해당하는 게시글을 삭제합니다.",
        responses={200: "게시글이 성공적으로 삭제되었습니다.", 404: "게시글을 찾을 수 없음"}
    ) # 스웨거 과제
    def delete(self, request, post_id):
        post = get_object_or_404(Post, id=post_id)
        post.delete()
        return Response(
            {
                "message": "게시글이 성공적으로 삭제되었습니다.",
                "post_id": post_id
            },
            status=status.HTTP_200_OK
        )

# 게시글을 Post(Create), Get(Read) 하는 뷰 로직
@require_http_methods(["POST", "GET"])   #함수 데코레이터, 특정 http method 만 허용합니다
def post_list(request):

    if request.method == "POST":

        # request.body의 byte -> 문자열 -> python 딕셔너리
        body = json.loads(request.body.decode('utf-8'))

        # 프론트에게서 user id를 넘겨받는다고 가정.
		# 외래키 필드의 경우, 객체 자체를 전달해줘야하기 때문에
        # id를 기반으로 user 객체를 조회해서 가져옵니다 !
        user_id = body.get('user')
        user = get_object_or_404(User, pk=user_id)

        # 새로운 데이터를 DB에 생성
        new_post = Post.objects.create(
            title = body['title'],
            content = body['content'],
            status = body['status'],
            writer = user
        )

        # Json 형태 반환 데이터 생성
        new_post_json = {
            "id" : new_post.id,
            "title" : new_post.title,
            "content" : new_post.content,
            "status" : new_post.status,
            "writer" : new_post.writer.username
        }

        return JsonResponse({
            'status' : 200,
            'message' : '게시글 생성 성공',
            'data' : new_post_json
        })
    
    # 게시글 전체 조회
    if request.method == "GET":
        post_all = Post.objects.all()

        # 각 데이터를 Json 형식으로 변환하여 리스트에 저장 (여러개의 게시글 내용을 담을 거라 리스트를 이용합니다)
        post_all_json = []

        for post in post_all:
            post_json = {
                "id" : post.id,
                "title" : post.title,
                "content" : post.content,
                "status" : post.status,
                "writer" : post.writer.username
            }
            post_all_json.append(post_json)

        return JsonResponse({
            'status' : 200,
            'message' : '게시글 목록 조회 성공',
            'data' : post_all_json
        })

# 게시글 단일조회(GET), 수정(PATCH), 삭제(DELETE) 로직
@require_http_methods(["GET","PATCH","DELETE"])
def post_detail(request, post_id):
    
    if request.method == "GET":
        post = get_object_or_404(Post, pk=post_id) # post_id 에 해당하는 Post 데이터 가져오기
    
        post_detail_json = {
            "id" : post.id,
            "title" : post.title,
            "content" : post.content,
            "status" : post.status,
            "writer" : post.writer.username
        }
        return JsonResponse({
            "status" : 200,
            'message' : '게시글 단일 조회 성공',
            "data": post_detail_json})
    
    if request.method == "PATCH":
        body = json.loads(request.body.decode('utf-8'))

        post_update = get_object_or_404(Post, pk=post_id)

        if 'title' in body:
            post_update.title = body['title']
        if 'content' in body:
            post_update.content = body['content']
        if 'status' in body:
            post_update.status = body['status']
        
        post_update.save()

        post_update_json = {
            "id" : post_update.id,
            "title" : post_update.title,
            "content" : post_update.content,
            "status" : post_update.status,
            "writer" : post_update.writer.username
        }

        return JsonResponse({
            'status': 200,
            'message' : '게시글 수정 성공',
            'data' : post_update_json
        })
    
    if request.method == "DELETE":
        post_delete = get_object_or_404(Post, pk=post_id)
        post_delete.delete()

        return JsonResponse({
            'status' : 200,
            'message' : '게시글 삭제 성공',
            'data' : None
        })

#--------------카테고리--------------#
# 카테고리 생성
@require_http_methods(["POST"])
def category_list(request):

    if request.method == "POST":
        body = json.loads(request.body.decode('utf-8'))

        new_category = Category.objects.create(
            title = body['title']
        )

        new_category_json = {
            "id" : new_category.id,
            "title" : new_category.title
        }

        return JsonResponse({
            'status' : 200,
            'message' : '카테고리 생성 성공',
            'data' : new_category_json
        })

# 게시글 카테고리 추가(연결)
@require_http_methods(["POST"])
def categoryLink_list(request):

    if request.method == "POST":
        body = json.loads(request.body.decode('utf-8'))

        post_id = body['post_id']
        post = get_object_or_404(Post, pk=post_id)

        category_id = body['category_id']
        category = get_object_or_404(Category, pk=category_id)

        new_categoryLink = CategoryLink.objects.create(
            post = post,
            category = category
        )

        new_categoryLink_json = {
            "post" : new_categoryLink.post.title,
            "category" : new_categoryLink.category.title
        }

        return JsonResponse({
            'status' : 200,
            'message' : '카테고리-게시글 연결 생성 성공',
            'data' : new_categoryLink_json
        })

# 카테고리 별 게시글
@require_http_methods(["GET"])
def posts_in_category(request, category_id):

    if not category_id:
        return JsonResponse({
            "status": 400,
            "message": "category_id 쿼리 파라미터가 필요합니다."
        }, status=400)
    
    post_in_category_all = CategoryLink.objects.filter(category_id = category_id).order_by('created_at')

    post_in_category_all_json = []
    for post_in_category in post_in_category_all:
        post_in_category_json = {
            "post_id" : post_in_category.post.id,
            "title" : post_in_category.post.title,
            "content" : post_in_category.post.content
        }
        post_in_category_all_json.append(post_in_category_json)
    
    return JsonResponse({
        'status' : 200,
        'message' : '해당 카테고리 전체 게시글 조회 성공',
        'data' : post_in_category_all_json
    })

#----------------DRF-API-과제----------------#
class CommentList(APIView):
    def post(self, request, format=None):
        post_id = request.data.get("post") # request.data에서 post_id를 가져오기
        post = get_object_or_404(Post, id=post_id)

        serializer = CommentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(post=post)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
class CommentsInPosts(APIView):   
    def get(self, request, post_id):
        comments = Comment.objects.filter(post_id=post_id)
        serializer = CommentSerializer(comments, many=True)
        return Response(serializer.data)
    
class CommentDetail(APIView):
    def delete(self, request, comment_id):
        comments = get_object_or_404(Comment, id=comment_id)
        comments.delete()
        return Response(
            {
                "message": "댓글 성공적으로 삭제되었습니다.",
                "comment_id": comment_id
            },
            status=status.HTTP_200_OK
        )
    
#----------------댓글----------------#
@require_http_methods(["POST"])
def comment_list(request):
    
    if request.method == "POST":

        body = json.loads(request.body.decode('utf-8'))
        user_id = body.get('user')
        user = get_object_or_404(User, pk=user_id)

        post_id = body.get('post')
        post = get_object_or_404(Post, pk=post_id)

        new_comment = Comment.objects.create(
            post = post,
            author_name = user.username,
            content = body['content'],
        )

        new_comment_json = {
            "id" : new_comment.id,
            "post" : new_comment.post.id,
            "author_name" : new_comment.author_name,
            "content" : new_comment.content
        }

        return JsonResponse({
            'status' : 200,
            'message' : '댓글 생성 성공',
            'data' : new_comment_json
        })

@require_http_methods(["GET"])
def comments_in_posts(request,post_id):
    
    if request.method == "GET":

        if not post_id:
            return JsonResponse({
                "status": 400,
                "message": "post_id 쿼리 파라미터가 필요합니다."
            }, status=400)

        # 2. 필터링 후 댓글 조회
        comment_all = Comment.objects.filter(post_id=post_id)

        # 3. JSON 변환
        comment_all_json = []
        for comment in comment_all:
            comment_json = {
                "id" : comment.id,
                "author": comment.author_name,
                "content": comment.content,
            }
            comment_all_json.append(comment_json)

        return JsonResponse({
            'status': 200,
            'message': '해당 게시글 전체 댓글 조회 성공',
            'data': comment_all_json
        })
    
class ImageUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]  # s3 과제 - 이미지 업로드를 위한 parser 설정
    
    @swagger_auto_schema(
        operation_summary="이미지 업로드",
        operation_description="이미지 파일을 S3에 업로드하고 업로드된 이미지 URL을 반환합니다.",
        manual_parameters=[
            openapi.Parameter(
                name='image',
                in_=openapi.IN_FORM,
                type=openapi.TYPE_FILE,
                required=True,
                description='업로드할 이미지 파일'
            )
        ],
        consumes=['multipart/form-data'],
        responses={
            201: ImageSerializer,
            400: "잘못된 요청",
            500: "S3 업로드 실패"
        }
    ) # 스웨거 과제 - 이미지 업로드 API 문서화
    def post(self, request):
        if 'image' not in request.FILES:
            return Response({"error": "No image file"}, status=status.HTTP_400_BAD_REQUEST)

        image_file = request.FILES['image']

        s3_client = boto3.client(
            "s3",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION
        )

        # s3과제 - UUID 사용하여 파일 이름을 고유하게 생성
        original_filename = image_file.name
        ext = os.path.splitext(original_filename)[1]
        unique_filename = f"{uuid.uuid4().hex}{ext}"

        # S3에 파일 저장
        file_path = f"uploads/{unique_filename}"
        # S3에 파일 업로드
        try:
            s3_client.put_object(
                Bucket=settings.AWS_STORAGE_BUCKET_NAME,
                Key=file_path,
                Body=image_file.read(),
                ContentType=image_file.content_type,
            )
        except Exception as e:
            return Response({"error": f"S3 Upload Failed: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # 업로드된 파일의 URL 생성
        image_url = f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/{file_path}"

        # DB에 저장
        image_instance = Image.objects.create(image_url=image_url)
        serializer = ImageSerializer(image_instance)


        return Response(serializer.data, status=status.HTTP_201_CREATED)

#----------------예외처리 실습용----------------#
'''
# 미들웨어 예외처리 실습용 함수 기반 뷰
@require_http_methods(["GET"])
def get_post_detail(reqeust, id):
    post = get_object_or_404(Post, pk=id)
    post_detail_json = {
        "id" : post.id,
        "title" : post.title,
        "content" : post.content,
        "status" : post.status,
        "user" : post.user.username
    }
    return JsonResponse({
        "status" : 200,
        "data": post_detail_json})

# 커스텀 예외처리 실습용 함수 기반 뷰
@require_http_methods(["GET"])
def get_post_detail(reqeust, id):
    try:
        post = Post.objects.get(id=id)
        post_detail_json = {
            "id" : post.id,
            "title" : post.title,
            "content" : post.content,
            "status" : post.status,
            "user" : post.user.username
        }
        return JsonResponse({
            "status" : 200,
            "data": post_detail_json})
    except Post.DoesNotExist:
        raise PostNotFoundException
'''
