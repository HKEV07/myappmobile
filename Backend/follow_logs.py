#!/usr/bin/env python
"""
Affiche les logs en temps réel pendant le test d'enregistrement
"""
import os
import sys
import time
import subprocess
from pathlib import Path

def follow_logs():
    """Suit les fichiers logs en temps réel"""
    
    log_dir = Path(__file__).parent / "logs"
    log_dir.mkdir(exist_ok=True)
    
    print("=" * 80)
    print("SUIVI DES LOGS EN TEMPS RÉEL")
    print("=" * 80)
    print(f"\nRépertoire des logs: {log_dir}")
    print("Fichiers à surveiller:")
    print("  - logs/claris.log")
    print("  - logs/email.log")
    print("  - logs/registration.log")
    print("\nEn attente de création de logs...\n")
    
    # Dictionnaire pour suivre la position dans chaque fichier
    file_positions = {}
    
    # Initialiser les positions
    log_files = {
        "logs/claris.log": "📊 CLARIS",
        "logs/email.log": "📧 EMAIL",
        "logs/registration.log": "👤 REGISTRATION"
    }
    
    for log_file in log_files:
        log_path = log_dir.parent / log_file
        file_positions[log_file] = 0
    
    try:
        while True:
            for log_file, label in log_files.items():
                log_path = log_dir.parent / log_file
                
                if log_path.exists():
                    file_size = os.path.getsize(log_path)
                    if file_positions[log_file] < file_size:
                        with open(log_path, 'r', encoding='utf-8') as f:
                            f.seek(file_positions[log_file])
                            new_lines = f.read()
                            if new_lines:
                                print(f"\n{label}:")
                                print(new_lines)
                            file_positions[log_file] = f.tell()
            
            time.sleep(1)
    
    except KeyboardInterrupt:
        print("\n\n✅ Suivi des logs arrêté")

if __name__ == "__main__":
    follow_logs()
