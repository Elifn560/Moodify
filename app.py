# app.py

import spotipy
from spotipy.oauth2 import SpotifyOAuth
from flask import Flask, redirect, url_for, session, request
import os # Session key'i için
from transformers import pipeline

# Türkçe duygu analizi modelini yükleme (Bu, ilk çalıştırmada biraz zaman alabilir)
# 'savasy/bert-base-turkish-sentiment-cased' Türkçe için en popüler ve güvenilir modellerden biridir.
try:
    sentiment_pipeline = pipeline("sentiment-analysis", model="savasy/bert-base-turkish-sentiment-cased")
    print("✅ Türkçe Duygu Analizi Modeli Yüklendi.")
except Exception as e:
    print(f"❌ Duygu Modeli Yüklenirken Hata Oluştu: {e}")

from config import SPOTIPY_CLIENT_ID, SPOTIPY_CLIENT_SECRET, SPOTIPY_REDIRECT_URI, SCOPE

# Flask Uygulamasını Başlatma
app = Flask(__name__)
# Güvenlik için bir gizli anahtar (secret key) belirleyelim
# Gerçek projelerde bu rastgele ve karmaşık olmalıdır.
app.secret_key = os.urandom(24) 

# SpotifyOAuth nesnesini tekrar tekrar kullanmak için bir fonksiyon
def create_spotify_oauth():
    return SpotifyOAuth(
        client_id=SPOTIPY_CLIENT_ID,
        client_secret=SPOTIPY_CLIENT_SECRET,
        redirect_uri=SPOTIPY_REDIRECT_URI,
        scope=SCOPE,
        cache_path=".spotify_cache" 
    )
# app.py'da herhangi bir yere, fonksiyonların arasına ekleyin (create_spotify_oauth'un altına olabilir)

def metin_duygu_analizi(metin):
    """
    Girilen Türkçe metni analiz eder ve duygu sonucunu döndürür.
    """
    sonuc = sentiment_pipeline(metin)[0]
    
    label = sonuc['label']
    score = sonuc['score'] * 100
    
    # Basit bir eşleme ile duyguyu bir 'VIBE' (ruh haline) çevirelim:
    if label == 'POSITIVE' and score > 80:
        vibe = "Enerjik ve Mutlu"
    elif label == 'POSITIVE':
        vibe = "Sakin ve Pozitif"
    elif label == 'NEGATIVE' and score > 80:
        vibe = "Hüzünlü ve Düşünceli"
    else:
        vibe = "Nötr veya Hafif Melankolik"

    return vibe, label, score

# 1. Rota: Ana Sayfa. Kullanıcıyı Spotify'a yönlendirir.
@app.route('/')
def index():
    # Session içinde Spotify token'ı var mı kontrol et
    if 'token_info' not in session:
        # Eğer token yoksa, kullanıcıyı Spotify giriş sayfasına yönlendir.
        sp_oauth = create_spotify_oauth()
        auth_url = sp_oauth.get_authorize_url()
        return f'<a href="{auth_url}">Spotify ile Giriş Yap</a>'
    
    # Token varsa, kullanıcı zaten giriş yapmıştır. Duygu girişi sayfasına yönlendir.
    return redirect(url_for('duygu_giris'))

# 2. Rota: Spotify'dan geri yönlendirmenin yakalandığı yer (Redirect URI).
@app.route('/callback')
def callback():
    sp_oauth = create_spotify_oauth()
    
    # Spotify'dan gelen kodu kullanarak erişim token'ını al
    code = request.args.get('code')
    token_info = sp_oauth.get_access_token(code)
    
    # Token'ı Flask session'ında sakla
    session['token_info'] = token_info
    
    # Başarılı girişi takiben duygu giriş sayfasına yönlendir.
    return redirect(url_for('duygu_giris'))

# 3. Rota: Duygu Girişi Sayfası (Projemizin ana işlevi burada olacak)
@app.route('/duygu_giris')
def duygu_giris():
    # Token'ı session'dan al
    token_info = session.get('token_info', None)
    
    if not token_info:
        return redirect(url_for('index')) # Token yoksa tekrar giriş yap
        
    # Token bilgisi ile Spotipy nesnesini oluştur
    sp = spotipy.Spotify(auth=token_info['access_token'])
    
    kullanici_adi = sp.me()['display_name']

    # Kullanıcının duygusunu gireceği basit bir HTML formu döndürelim
    html_form = f"""
    <h2>Merhaba, {kullanici_adi}!</h2>
    <h3>Bugün neler hissettiğini bir cümle ile belirt:</h3>
    <form action="{url_for('playlist_olustur')}" method="post">
        <input type="text" name="duygu_metni" placeholder="Örnek: 'Bugün çok enerjik hissediyorum.'" required size="50">
        <button type="submit">Moodify Benim İçin Çalma Listesi Oluştur!</button>
    </form>
    """
    return html_form

# 4. Rota: Playlist Oluşturma (Buraya Duygu Analizi ve Playlist mantığını ekleyeceğiz)
@app.route('/playlist_olustur', methods=['POST'])
def playlist_olustur():
    token_info = session.get('token_info', None)
    if not token_info:
        return redirect(url_for('index'))

    # Kullanıcının girdiği metni al
    duygu_metni = request.form['duygu_metni']
    
    # Duygu Analizi
    vibe, label, score = metin_duygu_analizi(duygu_metni)
    
    # Sonucu ekrana yazdır
    sonuc_html = f"""
    <h2>✅ Analiz Başarılı!</h2>
    <p>Girdiğiniz Metin: <b>"{duygu_metni}"</b></p>
    <p>Model Duygusu: <b>{label}</b> (Güven Skoru: {score:.2f}%)</p>
    <h3>Moodify VIBE'ı: <b>{vibe}</b></h3>
    
    <hr>
    <p>Şimdi, <b>{vibe}</b> duygusuna uygun şarkıları Spotify'dan çekmek için hazırlık yapıyoruz...</p>
    <a href="{url_for('duygu_giris')}">Yeni Bir Duygu Gir</a>
    """
    
    return sonuc_html
# app.py'ın EN ALTINA bu kısmı ekleyin

if __name__ == "__main__":
    # Portu 5001'e güncelleyin
    app.run(port=5001, debug=True)