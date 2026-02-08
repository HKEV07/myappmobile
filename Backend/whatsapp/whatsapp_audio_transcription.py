# ========================================
# whatsapp/whatsapp_audio_transcription.py
# ✅ DÉTECTION MULTI-LANGUES AVEC ESSAIS SÉQUENTIELS
# ========================================

import logging
import io
import tempfile
import os
import shutil
import requests
from django.conf import settings

logger = logging.getLogger(__name__)


# ========================================
# VÉRIFICATION FFMPEG
# ========================================

def check_ffmpeg_availability():
    """Vérifie si FFmpeg est disponible dans le système"""
    ffmpeg_path = shutil.which('ffmpeg')
    ffprobe_path = shutil.which('ffprobe')
    
    if ffmpeg_path and ffprobe_path:
        logger.info(f"✅ FFmpeg trouvé: {ffmpeg_path}")
        logger.info(f"✅ FFprobe trouvé: {ffprobe_path}")
        
        try:
            from pydub import AudioSegment
            AudioSegment.converter = ffmpeg_path
            AudioSegment.ffprobe = ffprobe_path
            logger.info("🔧 Chemins FFmpeg configurés dans pydub")
        except ImportError:
            logger.warning("⚠️ pydub pas encore importé")
        
        return True
    else:
        logger.error("❌ FFmpeg non trouvé dans le PATH")
        return False


# ========================================
# CONVERSION AUDIO
# ========================================

def convert_to_wav(audio_bytes, mime_type):
    """Convertit un fichier audio en WAV 16kHz mono (requis pour Azure Speech)"""
    try:
        if not check_ffmpeg_availability():
            raise Exception("FFmpeg non disponible. Installation requise.")
        
        from pydub import AudioSegment
        
        logger.info(f"🔄 Conversion {mime_type} vers WAV...")
        logger.info(f"📊 Taille fichier source: {len(audio_bytes)} bytes")
        
        # Déterminer le format source
        format_type = None
        if 'ogg' in mime_type.lower() or 'opus' in mime_type.lower():
            format_type = 'ogg'
            logger.info("   Format détecté: OGG/Opus")
        elif 'mp3' in mime_type.lower():
            format_type = 'mp3'
        elif 'm4a' in mime_type.lower() or 'aac' in mime_type.lower():
            format_type = 'm4a'
        elif 'amr' in mime_type.lower():
            format_type = 'amr'
        
        # Charger l'audio
        try:
            if format_type == 'ogg':
                audio = AudioSegment.from_file(io.BytesIO(audio_bytes), format='ogg', codec='libopus')
            elif format_type == 'mp3':
                audio = AudioSegment.from_mp3(io.BytesIO(audio_bytes))
            elif format_type == 'm4a':
                audio = AudioSegment.from_file(io.BytesIO(audio_bytes), format='m4a')
            elif format_type == 'amr':
                audio = AudioSegment.from_file(io.BytesIO(audio_bytes), format='amr')
            else:
                audio = AudioSegment.from_file(io.BytesIO(audio_bytes))
        except Exception as load_error:
            logger.error(f"❌ Erreur chargement audio: {load_error}")
            raise Exception(f"Format audio non supporté: {mime_type}")
        
        logger.info(f"✅ Audio chargé:")
        logger.info(f"   Durée: {len(audio) / 1000:.2f} secondes")
        logger.info(f"   Canaux: {audio.channels}")
        logger.info(f"   Sample rate: {audio.frame_rate} Hz")
        
        if len(audio) < 500:
            logger.warning("⚠️ Audio très court (< 0.5s)")
        
        # Convertir en WAV 16kHz mono (requis par Azure Speech API REST)
        audio_mono = audio.set_channels(1)
        audio_16k = audio_mono.set_frame_rate(16000)
        
        logger.info("🔧 Paramètres WAV appliqués:")
        logger.info("   Canaux: 1 (mono)")
        logger.info("   Sample rate: 16000 Hz")
        logger.info("   Format: 16-bit PCM")
        
        wav_buffer = io.BytesIO()
        audio_16k.export(
            wav_buffer, 
            format='wav',
            parameters=['-acodec', 'pcm_s16le']
        )
        wav_bytes = wav_buffer.getvalue()
        
        logger.info(f"✅ Conversion réussie: {len(wav_bytes)} bytes")
        
        return wav_bytes
        
    except Exception as e:
        logger.error(f"❌ Erreur conversion audio: {e}")
        logger.exception("Traceback complet:")
        raise Exception(f"Impossible de convertir l'audio: {str(e)}")


# ========================================
# 🆕 TRANSCRIPTION AVEC ESSAIS MULTI-LANGUES
# ========================================

def try_transcribe_with_language(wav_bytes, language, speech_key, speech_region):
    """
    Essaie de transcrire l'audio avec une langue spécifique.
    
    Retourne (transcription, confidence) ou (None, 0) si échec.
    """
    try:
        api_url = f"https://{speech_region}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1"
        
        headers = {
            'Ocp-Apim-Subscription-Key': speech_key,
            'Content-Type': 'audio/wav; codecs=audio/pcm; samplerate=16000',
            'Accept': 'application/json'
        }
        
        params = {
            'language': language,
            'format': 'detailed'
        }
        
        logger.info(f"🔄 Essai avec {language}...")
        
        response = requests.post(
            api_url,
            headers=headers,
            params=params,
            data=wav_bytes,
            timeout=30
        )
        
        logger.info(f"📡 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            recognition_status = result.get('RecognitionStatus', '')
            
            if recognition_status == 'Success':
                transcription = result.get('DisplayText', '')
                
                # Récupérer la confiance de la meilleure hypothèse
                nbest = result.get('NBest', [])
                confidence = 0.0
                if nbest and len(nbest) > 0:
                    confidence = nbest[0].get('Confidence', 0.0)
                
                if transcription:
                    logger.info(f"✅ Transcription réussie avec {language}")
                    logger.info(f"   Texte: {transcription[:100]}...")
                    logger.info(f"   Confiance: {confidence:.2f}")
                    return (transcription, confidence)
            
            elif recognition_status == 'NoMatch':
                logger.warning(f"⚠️ {language}: Aucune correspondance")
                return (None, 0.0)
            
            elif recognition_status == 'InitialSilenceTimeout':
                logger.warning(f"⚠️ {language}: Timeout silence")
                return (None, 0.0)
            
            elif recognition_status == 'BabbleTimeout':
                logger.warning(f"⚠️ {language}: Trop de bruit")
                return (None, 0.0)
            
            else:
                logger.warning(f"⚠️ {language}: Status inconnu - {recognition_status}")
                return (None, 0.0)
        
        elif response.status_code == 400:
            logger.error(f"❌ {language}: Erreur 400 - {response.text}")
            return (None, 0.0)
        
        elif response.status_code == 401:
            logger.error("❌ Erreur 401: Clé API invalide")
            return (None, 0.0)
        
        else:
            logger.error(f"❌ {language}: Erreur HTTP {response.status_code}")
            return (None, 0.0)
    
    except requests.exceptions.Timeout:
        logger.error(f"❌ {language}: Timeout")
        return (None, 0.0)
    
    except Exception as e:
        logger.error(f"❌ {language}: Erreur - {e}")
        return (None, 0.0)


def transcribe_audio_azure_rest(audio_bytes, mime_type='audio/ogg; codecs=opus'):
    """
    Transcrit un message audio en essayant séquentiellement plusieurs langues.
    
    ✅ Essaie: Français → Arabe → Anglais
    ✅ Retourne la meilleure transcription (confiance la plus élevée)
    """
    try:
        speech_key = getattr(settings, 'AZURE_SPEECH_KEY', None)
        speech_region = getattr(settings, 'AZURE_SPEECH_REGION', None)
        
        if not speech_key or not speech_region:
            logger.error("❌ Configuration Azure Speech manquante")
            logger.error("   Vérifiez AZURE_SPEECH_KEY et AZURE_SPEECH_REGION")
            return None
        
        logger.info("🎤 Transcription avec Azure Speech API REST (MULTI-LANGUES)...")
        logger.info(f"   Région: {speech_region}")
        logger.info(f"   Format audio: {mime_type}")
        logger.info(f"   Taille: {len(audio_bytes)} bytes")
        
        # 1️⃣ CONVERTIR L'AUDIO EN WAV 16kHz
        try:
            wav_bytes = convert_to_wav(audio_bytes, mime_type)
            logger.info(f"✅ Audio converti en WAV: {len(wav_bytes)} bytes")
        except Exception as conv_error:
            logger.error(f"❌ Échec conversion WAV: {conv_error}")
            return None
        
        # 2️⃣ ESSAYER SÉQUENTIELLEMENT CHAQUE LANGUE
        languages = getattr(settings, 'AZURE_SPEECH_LANGUAGES', ['fr-FR', 'ar-MA', 'en-US'])
        
        logger.info(f"🌍 Langues à essayer: {', '.join(languages)}")
        
        best_transcription = None
        best_confidence = 0.0
        best_language = None
        
        for language in languages:
            transcription, confidence = try_transcribe_with_language(
                wav_bytes, language, speech_key, speech_region
            )
            
            if transcription:
                # Garder la meilleure transcription (confiance la plus élevée)
                if confidence > best_confidence:
                    best_transcription = transcription
                    best_confidence = confidence
                    best_language = language
                
                # Si confiance élevée (>0.7), on peut s'arrêter
                if confidence > 0.7:
                    logger.info(f"✅ Confiance élevée ({confidence:.2f}), arrêt de la recherche")
                    break
        
        # 3️⃣ RETOURNER LE MEILLEUR RÉSULTAT
        if best_transcription:
            logger.info(f"🎯 Meilleure transcription:")
            logger.info(f"   Langue: {best_language}")
            logger.info(f"   Confiance: {best_confidence:.2f}")
            logger.info(f"   Texte: {best_transcription[:100]}...")
            return best_transcription
        else:
            logger.warning("⚠️ Aucune transcription réussie avec aucune langue")
            return None
        
    except Exception as e:
        logger.error(f"❌ Erreur transcription Azure REST: {e}")
        logger.exception("Traceback complet:")
        return None


# ========================================
# FONCTION PRINCIPALE
# ========================================

def transcribe_audio(audio_bytes, mime_type='audio/ogg; codecs=opus', method='azure'):
    """
    Transcrit un message audio avec détection automatique de langue.
    
    ✅ Support: Français, Arabe, Anglais
    ✅ Essaie séquentiellement chaque langue et retourne la meilleure
    """
    try:
        logger.info(f"🎤 Démarrage transcription (méthode: {method})")
        logger.info(f"📊 Taille audio: {len(audio_bytes)} bytes")
        logger.info(f"📝 Format: {mime_type}")
        
        if method == 'azure':
            return transcribe_audio_azure_rest(audio_bytes, mime_type)
        else:
            logger.error(f"❌ Méthode inconnue: {method}")
            return None
        
    except Exception as e:
        logger.error(f"❌ Erreur transcription: {e}")
        logger.exception("Traceback:")
        return None