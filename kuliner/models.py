from django.db import models
from PIL import Image
from io import BytesIO
from django.core.files.base import ContentFile
from django.conf import settings
import os
from django.utils.translation import gettext_lazy as _

class Kuliner(models.Model):
    title = models.CharField(
        max_length=255, 
        help_text=_("Dont more than 255 characters")
    )
    slug = models.SlugField(unique=True)
    location = models.CharField(blank=True, max_length=255)
    g_maps = models.URLField(blank=True, help_text=_("Google Maps URL"), max_length=2000)
    open_hours = models.DateTimeField(blank=True, null=True)
    close_hours = models.DateTimeField(blank=True, null=True)
    description = models.TextField(blank=True)
    guides = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title
    
class ListMenuKuliner(models.Model):
    kuliner = models.ForeignKey(Kuliner, on_delete=models.CASCADE, related_name='list_menu')
    list_menu = models.CharField(max_length=255)
    harga = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"List Menu for {self.kuliner.title}"

class ImageKuliner(models.Model):
    kuliner = models.ForeignKey(Kuliner, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='kuliner/', help_text="Image size max 10MB and max resolution 2000x2000px auto compress")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def compress_image(self, image, max_size=2000, quality=88):
        img = Image.open(image)
        
        # Pertahankan format original
        img_format = img.format or 'JPEG'
        
        # Convert colorspace jika diperlukan
        if img_format == 'JPEG' and img.mode != 'RGB':
            img = img.convert('RGB')
        elif img_format == 'PNG' and img.mode != 'RGBA':
            img = img.convert('RGBA')
            
        # Inisialisasi buffer di luar loop
        buffer = BytesIO()
        
        # Cek ukuran file (dalam bytes)
        img_size = image.size
        max_file_size = getattr(settings, 'MAX_IMAGE_SIZE', 5 * 1024 * 1024)  # 5MB default
        
        # Resize jika terlalu besar
        if img.size[0] > max_size or img.size[1] > max_size:
            ratio = min(max_size/img.size[0], max_size/img.size[1])
            new_size = tuple([int(x*ratio) for x in img.size])
            img = img.resize(new_size, Image.Resampling.LANCZOS)
        
        # Kompresi progresif
        while True:
            buffer.seek(0)
            buffer.truncate()
            
            # Simpan dengan progressive JPEG untuk file besar
            if img_format == 'JPEG':
                img.save(buffer, format=img_format, quality=quality, 
                        optimize=True, progressive=True)
            else:
                img.save(buffer, format=img_format, optimize=True)
            
            # Cek ukuran hasil
            img_size = buffer.tell()
            
            # Keluar dari loop jika ukuran sudah cukup kecil
            if img_size <= max_file_size:
                break
                
            # Kurangi quality atau size jika masih terlalu besar
            quality = max(quality - 5, 60)  # Minimal quality 60
            if quality == 60:  # Jika quality sudah minimal, kurangi ukuran
                max_size = int(max_size * 0.8)  # Kurangi size 20%
                ratio = min(max_size/img.size[0], max_size/img.size[1])
                new_size = tuple([int(x*ratio) for x in img.size])
                img = img.resize(new_size, Image.Resampling.LANCZOS)
            
            # Jika ukuran sudah minimal dan quality juga minimal, keluar dari loop
            if quality == 60 and max_size < 800:  # Minimal size 800px
                break
        
        # Generate nama file
        file_name = os.path.splitext(image.name)[0]
        extension = 'jpg' if img_format == 'JPEG' else img_format.lower()
        new_name = f"{file_name}_compressed.{extension}"
        
        return ContentFile(buffer.getvalue(), name=new_name)

    def save(self, *args, **kwargs):
        if self.image:
            # Kompresi hanya dilakukan saat upload gambar baru
            if not self.id:
                self.image = self.compress_image(self.image)
            # Jika gambar diubah
            elif hasattr(self, '_original_image') and self._original_image != self.image:
                self.image = self.compress_image(self.image)
        super().save(*args, **kwargs)
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Simpan gambar original untuk pengecekan perubahan
        self._original_image = self.image if self.id else None

    def __str__(self):
        return f"Image for {self.kuliner.title}"

