-- Ajouter la colonne cabinet_id si elle n'existe pas
ALTER TABLE mandats_comptables 
ADD COLUMN IF NOT EXISTS cabinet_id INTEGER REFERENCES cabinet_cabinet(id) ON DELETE CASCADE;

-- Supprimer les anciens mandats en attente
DELETE FROM mandats_comptables 
WHERE entreprise_id = (SELECT id FROM entreprises WHERE nom='YLUNOR')
  AND statut = 'en_attente';

-- Insérer un nouveau mandat pour le Cabinet 18
INSERT INTO mandats_comptables (
    entreprise_id, cabinet_id, comptable_nom, comptable_google_id, 
    comptable_adresse, comptable_telephone, comptable_email, 
    statut, date_creation
) VALUES (
    (SELECT id FROM entreprises WHERE nom='YLUNOR'),
    18,
    (SELECT nom FROM cabinet_cabinet WHERE id=18),
    'direct_18',
    (SELECT adresse FROM cabinet_cabinet WHERE id=18),
    (SELECT telephone FROM cabinet_cabinet WHERE id=18),
    (SELECT email FROM cabinet_cabinet WHERE id=18),
    'en_attente',
    NOW()
);

-- Vérifier le résultat
SELECT 
    mc.id, 
    mc.entreprise_id, 
    e.nom as entreprise,
    mc.cabinet_id,
    c.nom as cabinet,
    mc.comptable_nom,
    mc.statut
FROM mandats_comptables mc
LEFT JOIN entreprises e ON mc.entreprise_id = e.id
LEFT JOIN cabinet_cabinet c ON mc.cabinet_id = c.id
WHERE e.nom = 'YLUNOR'
ORDER BY mc.id DESC
LIMIT 5;
