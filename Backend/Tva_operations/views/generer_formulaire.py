# views/formulaires.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.http import FileResponse
from io import BytesIO
import os
from django.http import HttpResponse

from datetime import date
from ..serializers import GenererFormulaireSerializer
from PyPDF2 import PdfReader, PdfWriter
from PyPDF2.generic import NameObject, BooleanObject, DictionaryObject
import geocoder
from Tva_operations.services.update_historique import update_historique
from rest_framework.decorators import api_view, permission_classes ,authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def generer_formulaire(request):
    serializer = GenererFormulaireSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    try:
        current_user = request.user
        data = serializer.validated_data

        declaration_id = data.get("declaration_id")
        factures = data.get("factures")
        data_factures = factures

        ######################## Store Data in historique_declarations table ###################
        action = "Validation"
        commentaire = "Déclaration validée"
        update_historique(declaration_id, action, commentaire)
        #######################################################################################

        facture = data_factures[0]

        dateFacture = str(facture['dateFacture'])
        somme_totale_ht = sum(f['montantHT'] for f in data_factures)
        SOMME_HT_20 = sum(f["montantHT"] for f in data_factures if f["tauxTVA"] == "20.00")
        SOMME_TVA_20 = sum(f["tva"] for f in data_factures if f["tauxTVA"] == "20.00")
        SOMME_TVA_TOTAL = sum(f["tva"] for f in data_factures)

        devise = "MAD"
        SOMME_TVA_MAROC_20 = sum(f["tva"] for f in data_factures if devise == "MAD" and f["tauxTVA"] == "20.00")
        SOMME_TVA_MAROC_10 = sum(f["tva"] for f in data_factures if devise == "MAD" and f["tauxTVA"] == "10.00")
        SOMME_TVA_IMPORT_20 = sum(f["tva"] for f in data_factures if devise != "MAD" and f["tauxTVA"] == "20.00")
        SOMME_TVA_IMPORT_10 = sum(f["tva"] for f in data_factures if devise != "MAD" and f["tauxTVA"] == "10.00")

        total_tva_collecte = sum(f["tva"] for f in data_factures if f["type_op"] == "collectée")
        total_tva_deductible = sum(f["tva"] for f in data_factures if f["type_op"] == "déductible")
        tva_due = total_tva_collecte - total_tva_deductible

        if tva_due < 0:
            CREDIT_TVA = tva_due
            DEBIT_TVA = 0
        else:
            DEBIT_TVA = tva_due
            CREDIT_TVA = 0

        year, month, day = map(int, dateFacture.split('-'))
        g = geocoder.ip('me')
        
        user = request.user

        user_id = user.id
        first_name = user.first_name
        last_name = user.last_name
        email = user.email

        # If these are custom fields in your user model
        phone = getattr(user, "phone", None)
        denomination = getattr(user, "denomination", None)
        city = getattr(user, "city", None)
        workspace = getattr(user, "workspace", None)
        role = getattr(user, "role", None)
        address = getattr(user, "address", None)
        entreprise_id = getattr(user, "entreprise_id", None)
        must_change_password = getattr(user, "must_change_password", None)
                    
        today = date.today()

        # --- PDF ---
        current_dir = os.path.dirname(__file__)
        input_pdf_path = os.path.join(current_dir, "adc_080b_25i_avec_field.pdf")

        reader = PdfReader(input_pdf_path)
        writer = PdfWriter()
        writer.append(reader)

    # Construire le dictionnaire des valeurs (exemple simplifié)
        pdf_data = {
        'text_1zhlx': '✅',
        'text_2cams': 'valeur_2',
        'text_3qepb': 'valeur_3',
        'text_4cery': 'valeur_4',
        'text_5akmx': year,
        'text_6cunt': 'valeur_6',
        'text_7pagq': month,
        'text_8unlf': 'valeur_8',
        'text_9guta': 'valeur_9',
        'text_10tcjn': 'valeur_10',
        'text_11glfx': 'valeur_11',
        'text_12uaxz': denomination,
        'text_13fjhf': 'valeur_13',
        'text_14cbqc': address,
        'text_15pfah': city,
        'text_16dfob': somme_totale_ht,
        'text_17fogv': 'valeur_17',
        'text_18envg': 'valeur_18',
        'text_19alnu': 'valeur_19',
        'text_20cngp': 'valeur_20',
        'text_21hmlw': 'valeur_21',
        'text_22xlch': SOMME_HT_20,
        'text_23suqa': SOMME_HT_20,
        'text_24cizj': 'valeur_24',
        'text_25wzxq': 'valeur_25',
        'text_26zulx': 'valeur_26',
        'text_27xupz': 'valeur_27',
        'text_28ogok': 'valeur_28',
        'text_29whxy': 'valeur_29',
        'text_30aznp': 'valeur_30',
        'text_31wioi': 'valeur_31',
        'text_32ihbt': 'valeur_32',
        'text_33oasj': 'valeur_33',
        'text_34iehk': 'valeur_34',
        'text_35peqs': 'valeur_35', 
        'text_36kjzp': 'valeur_36',
        'text_37hlxr': 'valeur_37',
        'text_38laji': SOMME_TVA_20,
        'text_39wamn': SOMME_TVA_20,
        'text_40tyel': 'valeur_40',
        'text_41nqvu': 'valeur_41',
        'text_42xhwy': 'valeur_42',
        'text_43uyku': 'valeur_43',
        'text_44larr': 'valeur_44',
        'text_45ugbi': 'valeur_45',
        'text_46hla': 'valeur_46',
        'text_47says': 'valeur_47',
        'text_48ahbv': 'valeur_48',
        'text_49mpka': 'valeur_49',
        'text_50arbc': 'valeur_50',
        'text_51ntvx': 'valeur_51',
        'text_52zhtx': 'valeur_52',
        'text_53rktk': 'valeur_53',
        'text_54szwz': 'valeur_54',
        'text_55duaf': 'valeur_55',
        'text_56qup': 'valeur_56',
        'text_57merq': 'valeur_57',
        'text_58dulj': 'valeur_58',
        'text_59rxjs': 'valeur_59',
        'text_60aanb': 'valeur_60',
        'text_61ymcr': 'valeur_61',
        'text_62nzhu': 'valeur_62',
        'text_63biks': 'valeur_63',
        'text_64mlfb': 'valeur_64',
        'text_65eawk': 'valeur_65',
        'text_66wqti': 'valeur_66',
        'text_67vwda': 'valeur_67',
        'text_68esay': 'valeur_68',
        'text_69ntgn': 'valeur_69',
        'text_70lble': 'valeur_70',
        'text_71mkdh': 'valeur_71',
        'text_72oiqa': 'valeur_72',
        'text_73aigv': 'valeur_73',
        'text_74pspo': 'valeur_74',
        'text_75blxs': 'valeur_75',
        'text_76tmqh': 'valeur_76',
        'text_77psla': 'valeur_77',
        'text_78xnmg': 'valeur_78',
        'text_79nfks': 'valeur_79',
        'text_80hozx': 'valeur_80',
        'text_81uffg': 'valeur_81',
        'text_82caar': 'valeur_82',
        'text_83qxnw': 'valeur_83',
        'text_84grgw': 'valeur_84',
        'text_85qkqx': 'valeur_85',
        'text_86xotz': 'valeur_86',
        'text_87lhmm': 'valeur_87',
        'text_88mrnf': 'valeur_88',
        'text_89vvye': 'valeur_89',
        'text_90lmev': 'valeur_90',
        'text_91meli': 'valeur_91',
        'text_92awtg': 'valeur_92',
        'text_93iudb': 'valeur_93',
        'text_94hnmx': 'valeur_94', 
        'text_95wpby': 'valeur_95',
        'text_96zmwq': 'valeur_96',
        'text_97pfuo': 'valeur_97',
        'text_98yseo': 'valeur_98',
        'text_99rbmc': 'valeur_99',
        'text_100befz': 'valeur_100',
        'text_101osxa': 'valeur_101',
        'text_102qwpg': 'valeur_102',
        'text_103sqju': 'valeur_103',
        'text_104uaqr': 'valeur_104',
        'text_105nsli': 'valeur_105',
        'text_106bokj': 'valeur_106',
        'text_107hlfl': 'valeur_107',
        'text_108gthh': 'valeur_108',
        'text_109bpie': 'valeur_109', 
        'text_110wgrg': 'valeur_110',
        'text_111mduo': 'valeur_111',
        'text_112qhxi': 'valeur_112',
        'text_113eizq': 'valeur_113',
        'text_114jrar': 'valeur_114',
        'text_115xbai': 'valeur_115',
        'text_116hshv': 'valeur_116',
        'text_117qlqw': 'valeur_117',
        'text_118fry': 'valeur_118',
        'text_119ofz': 'valeur_119',
        'text_120gtbd': 'valeur_120',
        'text_121tyr': 'valeur_121',
        'text_122zhwe': 'valeur_122',
        'text_123axha': 'valeur_123',
        'text_124oy': 'valeur_124',
        'text_125mzdb': SOMME_TVA_TOTAL,
        'text_126pesm': 'valeur_126',
        'text_127ggmv': SOMME_TVA_TOTAL,
        'text_128vbgq': SOMME_TVA_20,
        'text_129jxeb': 'valeur_129',
        'text_130gakf': 'valeur_130',
        'text_131ndpo': 'valeur_131',
        'text_132ynna': 'valeur_132',
        'text_133wxiq': 'valeur_133',
        'text_134tfqm': 'valeur_134',
        'text_135qjsj': 'valeur_135',
        'text_136hyro': 'valeur_136',
        'text_137yerv': SOMME_TVA_IMPORT_20,
        'text_138llnp': SOMME_TVA_MAROC_20,
        'text_139sv': SOMME_TVA_IMPORT_10,
        'text_140dwat': SOMME_TVA_MAROC_10,
        'text_141xhsy': 'valeur_141',
        'text_142ugey': 'valeur_142',
        'text_143mfwe': 'valeur_143',
        'text_144vizk': 'valeur_144',
        'text_145hgmg': 'valeur_145',
        'text_146brtt': 'valeur_146',
        'text_147vcep': 'valeur_147',
        'text_148rwmt': 'valeur_148',
        'text_149rqur': 'valeur_149',
        'text_150xvnc': 'valeur_150',
        'text_151vbk': 'valeur_151',
        'text_152fptk': 'valeur_152',
        'text_153yvin': 'valeur_153',
        'text_154ytro': 'valeur_154',
        'text_155fdke': 'valeur_155',
        'text_156ijkb': 'valeur_156',
        'text_157owbz': 'valeur_157',
        'text_158bplx': 'valeur_158',
        'text_159wfnu': 'valeur_159',
        'text_160dccc': 'valeur_160',
        'text_161nnor': 'valeur_161',
        'text_162csxc': 'valeur_162',
        'text_163gtcp': 'valeur_163',
        'text_164hxki': 'valeur_164',
        'text_165axmw': 'valeur_165',
        'text_166leak': 'valeur_166',
        'text_167cunn': 'valeur_167',
        'text_168rxzl': 'valeur_168',
        'text_169azkh': 'valeur_169',
        'text_170iiag': 'valeur_170',
        'text_171bpog': 'valeur_171',
        'text_172ashy': 'valeur_172',
        'text_173bqng': 'valeur_173',
        'text_174fbdl': 'valeur_174',
        'text_175ywbo': SOMME_TVA_MAROC_10,
        'text_176pcgo': SOMME_TVA_IMPORT_10,
        'text_177txhb': SOMME_TVA_MAROC_20,
        'text_178uhqi': SOMME_TVA_IMPORT_20,
        'text_179cxvp': 'valeur_179',
        'text_180byrp': 'valeur_180',
        'text_181uocc': 'valeur_181',
        'text_182vegn': 'valeur_182',
        'text_183sksx': 'valeur_183',
        'text_184mzwv': 'valeur_184',
        'text_185fucz': 'valeur_185',
        'text_186qurn': 'valeur_186',
        'text_187ixjs': 'valeur_187',
        'text_188zrjd': 'valeur_188',
        'text_189lkvn': 'valeur_189',
        'text_190mvzp': 'valeur_190',
        'text_191aexo': 'valeur_191',
        'text_192jsva': 'valeur_192',
        'text_193xfvf': 'valeur_193',
        'text_194wbal': 'valeur_194',
        'text_195azhg': 'valeur_195',
        'text_196wxif': 'valeur_196',
        'text_197ssck': 'valeur_197',
        'text_198elem': 'valeur_198',
        'text_199tnrf': 'valeur_199',
        'text_200cpyu': 'valeur_200',
        'text_201idus': 'valeur_201',
        'text_202nziz': 'valeur_202',
        'text_203npxs': 'valeur_203',
        'text_204gzdp': 'valeur_204',
        'text_205ozlf': 'valeur_205',
        'text_206ktof': 'valeur_206',
        'text_207okaw': 'valeur_207',
        'text_208fuzm': 'valeur_208',
        'text_209yjii': 'valeur_209',
        'text_210tiwu': 'valeur_210',
        'text_211tnmv': 'valeur_211',
        'text_212fszy': 'valeur_212',
        'text_213yxur': 'valeur_213',
        'text_214vgoa': 'valeur_214',
        'text_215lhq': 'valeur_215',
        'text_216zoon': 'valeur_216',
        'text_217racw': 'valeur_217',
        'text_218mzzf': 'valeur_218',
        'text_219bkgx': 'valeur_219',
        'text_220zhqw': 'valeur_220',
        'text_221lajt': 'valeur_221',
        'text_222kejc': 'valeur_222',
        'text_223aiem': 'valeur_223',
        'text_224upyq': 'valeur_224',
        'text_225jyl': 'valeur_225',
        'text_226yixh': 'valeur_226',
        'text_227hzco': 'valeur_227',
        'text_228rkzs': SOMME_TVA_TOTAL,
        'text_229ijpn': CREDIT_TVA , 'text_230hjdv': 'valeur_230', 'text_231higo': 'valeur_231',
        'text_232ezo': 'valeur_232', 'text_233srld': 'valeur_233', 'text_234ewrx': 'valeur_234', 
        'text_235xuon': 'valeur_235', 'text_236mcbx': total_tva_deductible, 'text_237culx': tva_due,
        'text_238grna': 'valeur_238', 'text_239sxfu': 'valeur_239', 'text_240qvop': 'valeur_240',
        'text_241omxt': f"{g.city, g.state}" , 'text_242yzkb': today, 'text_244ujqc': 'valeur_243',
        'text_245gcyl': 'valeur_244', 'text_246iclv': 'valeur_245', 'text_247hesr': 'valeur_246',
        'text_248ehxd': 'valeur_247', 'text_249tczd': today, 'text_250hhna': 'valeur_249',
        'text_251xgvz': 'valeur_250', 'text_252fjlk': 'valeur_251', 'text_253pyig': 'valeur_252', 
        'text_254vqls': 'valeur_253', 'text_255unym': 'valeur_254', 'text_256dodi': 'valeur_255'
        }

    # Ajouter tous les champs texte de ton PDF ici (valeur_XXX)

        for i in range(len(writer.pages)):
            writer.update_page_form_field_values(writer.pages[i], pdf_data)

        # Forcer NeedAppearances
        if "/AcroForm" in writer._root_object:
            writer._root_object["/AcroForm"].update({
                NameObject("/NeedAppearances"): BooleanObject(True)
            })
        else:
            writer._root_object.update({
                NameObject("/AcroForm"): DictionaryObject({
                    NameObject("/NeedAppearances"): BooleanObject(True)
                })
            })

        pdf_buffer = BytesIO()
        writer.write(pdf_buffer)
        pdf_buffer.seek(0)

        response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="formulaire_rempli.pdf"'
        return response

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
