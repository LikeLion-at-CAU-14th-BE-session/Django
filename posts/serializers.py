### Model Serializer case

from rest_framework import serializers
from .models import Post, Comment, Image

from config.custom_api_exceptions import PostConflictException # 추가 - 게시글 제목 중복 예외처리

class PostSerializer(serializers.ModelSerializer):
  title = serializers.CharField(
        required=True,
        allow_blank=False,
        error_messages={
            "required": "title은 필수입니다.",
            "blank": "title은 비어 있을 수 없습니다."
        }
    )
  content = serializers.CharField(
      required=True,
      allow_blank=False,
      error_messages={
          "required": "content는 필수입니다.",
          "blank": "content는 비어 있을 수 없습니다."
      }
  )
  writer = serializers.CharField(
      required=True,
      allow_blank=False,
      error_messages={
          "required": "writer는 필수입니다.",
          "blank": "writer는 비어 있을 수 없습니다."
      }
  )
  
  # 중복된 게시글 제목이 있다면 예외 발생
  def validate(self, data):
    if Post.objects.filter(title=data['title']).exists():
      raise PostConflictException(detail=f"A post with title: '{data['title']}' already exists.")
    
    return data
  
  class Meta:
    model = Post    # serializer가 어떤 모델을 기반으로 만들어지는지 >> post
    fields = "__all__"  # 모델에서 어떤 필드를 가져올지 >> 전체 필드

# DRF-API-과제
class CommentSerializer(serializers.ModelSerializer):
  content = serializers.CharField(
        min_length=15,
        error_messages={
            "min_length": "댓글은 최소 15자 이상 작성해주세요.",
        }
    )
  
  class Meta:
    model = Comment
    fields = "__all__"
    read_only_fields = ['id', 'created_at'] # 클라이언트 수정 불가 필드

# 이미지 업로드용 Serializer
class ImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Image
        fields = "__all__"