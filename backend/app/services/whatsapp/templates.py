from __future__ import annotations

from typing import Any

LANGUAGES = ["en", "hi", "ta", "te", "bn", "mr"]


class WhatsAppTemplates:
    """Pre-approved WhatsApp message templates for common health interactions."""

    WELCOME = {
        "name": "abdm_welcome",
        "language": "en",
        "components": [
            {
                "type": "header",
                "parameters": [{"type": "text", "text": "{{patient_name}}"}],
            },
            {
                "type": "body",
                "parameters": [
                    {"type": "text", "text": "{{language_name}}"},
                ],
            },
        ],
    }

    RECORDS_LINKED = {
        "name": "abdm_records_linked",
        "language": "en",
    }

    EXPLAIN_RESULT = {
        "name": "abdm_explain_result",
        "language": "en",
    }

    EMERGENCY_ALERT = {
        "name": "abdm_emergency",
        "language": "en",
    }

    @classmethod
    def welcome_message(cls, patient_name: str = "", language: str = "en") -> dict[str, str]:
        messages: dict[str, dict[str, str]] = {
            "en": {
                "header": f"Hello {patient_name}!",
                "body": (
                    "I'm your ABDM Patient Copilot. I can help you understand your health records, "
                    "lab results, medications, and conditions.\n\n"
                    "Your health data stays private and secure. What would you like to know?"
                ),
            },
            "hi": {
                "header": f"नमस्ते {patient_name}!",
                "body": (
                    "मैं आपका ABDM पेशेंट कोपायलट हूं। मैं आपके स्वास्थ्य रिकॉर्ड, "
                    "लैब रिजल्ट, दवाइयों और बीमारियों को समझने में मदद कर सकता हूं।\n\n"
                    "आपका स्वास्थ्य डेटा निजी और सुरक्षित रहता है। आप क्या जानना चाहेंगे?"
                ),
            },
            "ta": {
                "header": f"வணக்கம் {patient_name}!",
                "body": (
                    "நான் உங்கள் ABDM நோயாளி கோபைலட். உங்கள் சுகாதார பதிவுகள், "
                    "ஆய்வக முடிவுகள், மருந்துகள் மற்றும் நோய்களை புரிந்துகொள்ள உதவ முடியும்.\n\n"
                    "உங்கள் சுகாதார தரவு தனிப்பட்டதாகவும் பாதுகாப்பாகவும் உள்ளது. நீங்கள் என்ன தெரிந்துகொள்ள விரும்புகிறீர்கள்?"
                ),
            },
            "te": {
                "header": f"నమస్కారం {patient_name}!",
                "body": (
                    "నేను మీ ABDM పేషెంట్ కోపైలట్. మీ ఆరోగ్య రికార్డులు, "
                    "ల్యాబ్ ఫలితాలు, మందులు మరియు పరిస్థితులను అర్థం చేసుకోవడానికి సహాయం చేయగలను.\n\n"
                    "మీ ఆరోగ్య డేటా గోప్యంగా మరియు సురక్షితంగా ఉంటుంది. మీరు ఏమి తెలుసుకోవాలనుకుంటున్నారు?"
                ),
            },
            "bn": {
                "header": f"হ্যালো {patient_name}!",
                "body": (
                    "আমি আপনার ABDM পেশেন্ট কোপাইলট। আমি আপনার স্বাস্থ্য রেকর্ড, "
                    "ল্যাব ফলাফল, ওষুধ এবং অবস্থা বুঝতে সাহায্য করতে পারি।\n\n"
                    "আপনার স্বাস্থ্য ডেটা ব্যক্তিগত এবং সুরক্ষিত থাকে। আপনি কী জানতে চান?"
                ),
            },
            "mr": {
                "header": f"नमस्कार {patient_name}!",
                "body": (
                    "मी तुमचा ABDM पेशंट कोपायलट आहे. मी तुमच्या आरोग्य नोंदी, "
                    "लॅब निकाल, औषधे आणि परिस्थिती समजण्यास मदत करू शकतो.\n\n"
                    "तुमचा आरोग्य डेटा खाजगी आणि सुरक्षित राहतो. तुम्हाला काय जाणून घ्यायचे आहे?"
                ),
            },
        }
        return messages.get(language, messages["en"])

    @classmethod
    def records_summary(cls, summary_text: str, language: str = "en") -> dict[str, str]:
        labels: dict[str, dict[str, str]] = {
            "en": {"title": "Your Health Records", "footer": "Reply with your question"},
            "hi": {"title": "आपके स्वास्थ्य रिकॉर्ड", "footer": "अपना प्रश्न भेजें"},
            "ta": {"title": "உங்கள் சுகாதார பதிவுகள்", "footer": "உங்கள் கேள்வியை அனுப்பவும்"},
            "te": {"title": "మీ ఆరోగ్య రికార్డులు", "footer": "మీ ప్రశ్నను పంపండి"},
            "bn": {"title": "আপনার স্বাস্থ্য রেকর্ড", "footer": "আপনার প্রশ্ন পাঠান"},
            "mr": {"title": "तुमच्या आरोग्य नोंदी", "footer": "तुमचा प्रश्न पाठवा"},
        }
        l = labels.get(language, labels["en"])
        return {"header": l["title"], "body": summary_text, "footer": l["footer"]}

    @classmethod
    def emergency_message(cls, language: str = "en") -> str:
        messages: dict[str, str] = {
            "en": "MEDICAL ALERT: This sounds like an emergency. Please call 108 (ambulance) or 112 (emergency services) immediately. Do not wait for a reply.",
            "hi": "चिकित्सा अलर्ट: यह एक आपातकाल जैसा लगता है। कृपया तुरंत 108 (एम्बुलेंस) या 112 (आपातकालीन सेवा) पर कॉल करें। उत्तर की प्रतीक्षा न करें।",
            "ta": "மருத்துவ எச்சரிக்கை: இது அவசரநிலை போல் தெரிகிறது. உடனடியாக 108 (ஆம்புலன்ஸ்) அல்லது 112 (அவசர சேவைகள்) அழைக்கவும். பதிலுக்கு காத்திருக்க வேண்டாம்.",
            "te": "వైద్య హెచ్చరిక: ఇది అత్యవసర పరిస్థితిలా ఉంది. వెంటనే 108 (అంబులెన్స్) లేదా 112 (అత్యవసర సేవలు)కు కాల్ చేయండి. సమాధానం కోసం వేచి ఉండకండి.",
            "bn": "চিকিৎসা সতর্কতা: এটি জরুরি অবস্থা বলে মনে হচ্ছে। অবিলম্বে ১০৮ (অ্যাম্বুলেন্স) বা ১১২ (জরুরি পরিষেবা) এ কল করুন। উত্তরের জন্য অপেক্ষা করবেন না।",
            "mr": "वैद्यकीय सूचना: ही आणीबाणी असल्यासारखी वाटते. कृपया ताबडतोब १०८ (रुग्णवाहिका) किंवा ११२ (आणीबाणी सेवा) वर कॉल करा. उत्तराची वाट पाहू नका.",
        }
        return messages.get(language, messages["en"])

    @classmethod
    def no_records_linked(cls, language: str = "en") -> str:
        messages: dict[str, str] = {
            "en": "No health records are linked yet. To link your records, please verify your ABHA ID first. Type 'link' to begin.",
            "hi": "अभी तक कोई स्वास्थ्य रिकॉर्ड लिंक नहीं है। अपने रिकॉर्ड लिंक करने के लिए, पहले अपनी ABHA ID सत्यापित करें। शुरू करने के लिए 'link' टाइप करें।",
            "ta": "இதுவரை எந்த சுகாதார பதிவுகளும் இணைக்கப்படவில்லை. உங்கள் பதிவுகளை இணைக்க, முதலில் உங்கள் ABHA ID ஐ சரிபார்க்கவும். தொடங்க 'link' என தட்டச்சு செய்யவும்.",
            "te": "ఇప్పటివరకు ఆరోగ్య రికార్డులు లింక్ చేయబడలేదు. మీ రికార్డులను లింక్ చేయడానికి, ముందుగా మీ ABHA IDని ధృవీకరించండి. ప్రారంభించడానికి 'link' అని టైప్ చేయండి.",
            "bn": "এখনও কোনও স্বাস্থ্য রেকর্ড লিঙ্ক করা হয়নি। আপনার রেকর্ড লিঙ্ক করতে, প্রথমে আপনার ABHA ID যাচাই করুন। শুরু করতে 'link' টাইপ করুন।",
            "mr": "अद्याप कोणत्याही आरोग्य नोंदी लिंक केलेल्या नाहीत. तुमच्या नोंदी लिंक करण्यासाठी, प्रथम तुमचा ABHA ID सत्यापित करा. सुरू करण्यासाठी 'link' टाइप करा.",
        }
        return messages.get(language, messages["en"])

    @classmethod
    def disclaimer(cls, language: str = "en") -> str:
        disclaimers = {
            "en": "This information is for educational purposes only. Please consult your doctor for medical advice.",
            "hi": "यह जानकारी केवल शैक्षिक उद्देश्यों के लिए है। कृपया चिकित्सा सलाह के लिए अपने डॉक्टर से परामर्श करें।",
            "ta": "இந்த தகவல் கல்வி நோக்கங்களுக்காக மட்டுமே. மருத்துவ ஆலோசனைக்கு உங்கள் மருத்துவரை அணுகவும்.",
            "te": "ఈ సమాచారం విద్యా ప్రయోజనాల కోసం మాత్రమే. వైద్య సలహా కోసం దయచేసి మీ వైద్యుడిని సంప్రదించండి.",
            "bn": "এই তথ্য শুধুমাত্র শিক্ষামূলক উদ্দেশ্যে। চিকিৎসা পরামর্শের জন্য আপনার ডাক্তারের সাথে পরামর্শ করুন।",
            "mr": "ही माहिती केवळ शैक्षणिक उद्देशांसाठी आहे. कृपया वैद्यकीय सल्ल्यासाठी आपल्या डॉक्टरांचा सल्ला घ्या.",
        }
        return disclaimers.get(language, disclaimers["en"])
