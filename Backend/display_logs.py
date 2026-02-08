#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Affiche le contenu des fichiers logs actuels
"""
import os
import sys
from pathlib import Path

# Forcer UTF-8 sur la sortie
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def display_logs():
    """Affiche tous les logs"""
    
    base_dir = Path(__file__).parent
    log_files = {
        "logs/claris.log": "📊 LOG GÉNÉRAL DJANGO",
        "logs/email.log": "📧 LOG EMAIL SENDER",
        "logs/registration.log": "👤 LOG ENREGISTREMENT"
    }
    
    print("=" * 80)
    print("AFFICHAGE DES FICHIERS LOGS")
    print("=" * 80)
    
    for log_file, label in log_files.items():
        log_path = base_dir / log_file
        print(f"\n{label}")
        print(f"Chemin: {log_path}")
        print("-" * 80)
        
        if log_path.exists():
            with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                if content:
                    lines = content.split('\n')
                    # Afficher les 50 dernières lignes
                    if len(lines) > 50:
                        print("...(début du fichier omis)...\n")
                        print('\n'.join(lines[-50:]))
                    else:
                        print(content)
                else:
                    print("(aucun contenu)")
        else:
            print(f"❌ Fichier non trouvé")
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    display_logs()
