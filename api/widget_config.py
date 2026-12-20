"""
Widget configuration served by GET /v1/config (Day 4): interface text, suggested questions and guided journeys in
English, Hindi and Hinglish. Kept server-side so the bank can change wording or journeys without a new widget release.

A guided journey is a few taps that end in a normal question:
    steps   each step asks one thing and stores the chosen option's value under `slot`
    ask     the question sent at the end; {slot} placeholders are filled from the choices
So 'FD rates' -> 'Senior citizen' -> '2 years' sends "What is the FD interest rate for senior citizens for 2 years?".
The answer then goes through the same pipeline as a typed question - no separate logic, nothing hard-coded about rates.
"""

LANGUAGES = [
    {"code": "english", "label": "English"},
    {"code": "hindi", "label": "हिंदी"},
    {"code": "hinglish", "label": "Hinglish"},
]

STRINGS = {
    "english": {
        "title": "AU Bank Assistant",
        "subtitle": "Answers from au.bank.in",
        "open": "Ask AU Bank",
        "close": "Close",
        "placeholder": "Ask about accounts, FDs, cards, loans…",
        "send": "Send",
        "voice_start": "Speak your question",
        "voice_stop": "Stop recording",
        "listening": "Listening… press the microphone again when you finish.",
        "transcribing": "Converting your speech…",
        "voice_cancel": "Cancel voice input",
        "voice_check": "Check the text, then press Send.",
        "voice_error": "Sorry, I couldn't hear that. Please try again or type your question.",
        "mic_denied": "Microphone access is blocked. Allow it in your browser settings, or type your question.",
        "speak_on": "Read answers aloud",
        "speak_off": "Stop reading answers aloud",
        "greeting": "Hi! I can answer questions about AU Small Finance Bank's products, rates and services, "
                    "using information from the bank's website.",
        "disclaimer": "AI answers from au.bank.in - check important details on the linked page. "
                      "Never share your OTP, PIN, CVV or passwords here.",
        "suggested": "Try asking",
        "journeys": "Guided help",
        "back": "Back",
        "restart": "Start again",
        "sources": "Sources",
        "follow_ups": "You could also ask",
        "helpful": "Was this helpful?",
        "yes": "Yes",
        "no": "No",
        "comment_placeholder": "What was missing or wrong? (optional)",
        "comment_placeholder_yes": "Anything you liked or would add? (optional)",
        "submit": "Submit",
        "thanks": "Thanks for the feedback.",
        "thinking": "Working on it…",
        "error": "Sorry, something went wrong. Please try again, or call 1800 1200 1200.",
        "too_long": "Please keep your question under {max} characters.",
        "language": "Language",
        "new_chat": "New chat",
        "continue_chat": "Continue in chat",
        "effective": "w.e.f.",
        "checked": "checked on",
        "steps": {"understand": "Understanding your question", "route": "Choosing how to help",
                  "search": "Searching AU Bank's website", "generate": "Writing the answer",
                  "verify": "Checking numbers and dates", "finalize": "Adding sources"},
    },
    "hindi": {
        "title": "AU बैंक सहायक",
        "subtitle": "au.bank.in से जानकारी",
        "open": "AU बैंक से पूछें",
        "close": "बंद करें",
        "placeholder": "खाते, FD, कार्ड, लोन के बारे में पूछें…",
        "send": "भेजें",
        "voice_start": "बोलकर पूछें",
        "voice_stop": "रिकॉर्डिंग रोकें",
        "listening": "सुन रहे हैं… बोलने के बाद माइक्रोफ़ोन फिर से दबाएँ।",
        "transcribing": "आपकी आवाज़ को लिख रहे हैं…",
        "voice_cancel": "आवाज़ इनपुट रद्द करें",
        "voice_check": "टेक्स्ट देख लें, फिर भेजें दबाएँ।",
        "voice_error": "माफ़ कीजिए, आवाज़ साफ़ नहीं सुनाई दी। फिर से कोशिश करें या टाइप करें।",
        "mic_denied": "माइक्रोफ़ोन की अनुमति बंद है। ब्राउज़र सेटिंग में अनुमति दें, या सवाल टाइप करें।",
        "speak_on": "जवाब सुनाएँ",
        "speak_off": "जवाब सुनाना बंद करें",
        "greeting": "नमस्ते! मैं बैंक की वेबसाइट की जानकारी से AU स्मॉल फाइनेंस बैंक के प्रोडक्ट, दरों और सेवाओं के "
                    "बारे में सवालों के जवाब दे सकता हूँ।",
        "disclaimer": "AI जवाब au.bank.in से - ज़रूरी जानकारी दिए गए पेज पर जाँच लें। "
                      "यहाँ कभी भी OTP, PIN, CVV या पासवर्ड न लिखें।",
        "suggested": "ये पूछ कर देखें",
        "journeys": "चरण-दर-चरण मदद",
        "back": "पीछे",
        "restart": "फिर से शुरू करें",
        "sources": "स्रोत",
        "follow_ups": "आप यह भी पूछ सकते हैं",
        "helpful": "क्या यह मददगार था?",
        "yes": "हाँ",
        "no": "नहीं",
        "comment_placeholder": "क्या कमी थी या क्या गलत था? (वैकल्पिक)",
        "comment_placeholder_yes": "क्या अच्छा लगा या क्या जोड़ना चाहेंगे? (वैकल्पिक)",
        "submit": "भेजें",
        "thanks": "आपकी राय के लिए धन्यवाद।",
        "thinking": "जवाब तैयार हो रहा है…",
        "error": "माफ़ कीजिए, कुछ गड़बड़ हो गई। फिर से कोशिश करें या 1800 1200 1200 पर कॉल करें।",
        "too_long": "कृपया सवाल {max} अक्षरों से छोटा रखें।",
        "language": "भाषा",
        "new_chat": "नई बातचीत",
        "continue_chat": "चैट में जारी रखें",
        "effective": "लागू",
        "checked": "जाँचा गया",
        "steps": {"understand": "सवाल समझ रहे हैं", "route": "मदद का तरीका चुन रहे हैं",
                  "search": "AU बैंक की वेबसाइट में खोज रहे हैं", "generate": "जवाब लिख रहे हैं",
                  "verify": "अंक और तारीखें जाँच रहे हैं", "finalize": "स्रोत जोड़ रहे हैं"},
    },
    "hinglish": {
        "title": "AU Bank Assistant",
        "subtitle": "au.bank.in se jaankari",
        "open": "AU Bank se poochhein",
        "close": "Band karein",
        "placeholder": "Account, FD, card, loan ke baare mein poochhein…",
        "send": "Bhejein",
        "voice_start": "Bolkar poochhein",
        "voice_stop": "Recording rokein",
        "listening": "Sun rahe hain… bolne ke baad mic dobara dabaayein.",
        "transcribing": "Aapki awaaz likh rahe hain…",
        "voice_cancel": "Voice input cancel karein",
        "voice_check": "Text check karein, phir Send dabayein.",
        "voice_error": "Maaf kijiye, awaaz saaf nahi suni. Dobara try karein ya type karein.",
        "mic_denied": "Microphone ki permission band hai. Browser settings mein allow karein, ya sawaal type karein.",
        "speak_on": "Jawab sunaayein",
        "speak_off": "Jawab sunaana band karein",
        "greeting": "Namaste! Main bank ki website ki jaankari se AU Small Finance Bank ke products, rates aur "
                    "services ke sawaalon ka jawab de sakta hoon.",
        "disclaimer": "AI jawab au.bank.in se - zaroori details diye gaye page par check karein. "
                      "Yahan kabhi bhi OTP, PIN, CVV ya password na likhein.",
        "suggested": "Ye poochh kar dekhein",
        "journeys": "Step-by-step madad",
        "back": "Peeche",
        "restart": "Phir se shuru karein",
        "sources": "Sources",
        "follow_ups": "Aap ye bhi poochh sakte hain",
        "helpful": "Kya ye madadgaar tha?",
        "yes": "Haan",
        "no": "Nahin",
        "comment_placeholder": "Kya kami thi ya kya galat tha? (optional)",
        "comment_placeholder_yes": "Kya accha laga ya kya add karna chahenge? (optional)",
        "submit": "Bhejein",
        "thanks": "Feedback ke liye dhanyavaad.",
        "thinking": "Jawab taiyaar ho raha hai…",
        "error": "Maaf kijiye, kuch gadbad ho gayi. Phir se try karein ya 1800 1200 1200 par call karein.",
        "too_long": "Kripya sawaal {max} characters se chhota rakhein.",
        "language": "Bhasha",
        "new_chat": "Nayi baatcheet",
        "continue_chat": "Chat mein jaari rakhein",
        "effective": "w.e.f.",
        "checked": "checked",
        "steps": {"understand": "Sawaal samajh rahe hain", "route": "Madad ka tareeka chun rahe hain",
                  "search": "AU Bank ki website mein dhoondh rahe hain", "generate": "Jawab likh rahe hain",
                  "verify": "Numbers aur dates check kar rahe hain", "finalize": "Sources jod rahe hain"},
    },
}

SUGGESTED = {
    "english": ["What are the FD interest rates for senior citizens?", "How do I block my debit card?",
                "Which documents do I need to open a savings account?", "What is the NEFT daily limit on the app?"],
    "hindi": ["वरिष्ठ नागरिकों के लिए FD की ब्याज दरें क्या हैं?", "मैं अपना डेबिट कार्ड कैसे ब्लॉक करूँ?",
              "बचत खाता खोलने के लिए कौन से दस्तावेज़ चाहिए?", "ऐप से NEFT की दैनिक सीमा कितनी है?"],
    "hinglish": ["Senior citizen ke liye FD rates kya hain?", "Debit card block kaise karein?",
                 "Savings account kholne ke liye kaun se documents chahiye?", "App se NEFT ka daily limit kitna hai?"],
}


def _opt(label: str, value: str) -> dict:
    return {"label": label, "value": value}


# Journeys per language. Values are what goes into the question, in that language.
JOURNEYS = {
    "english": [
        {"id": "fd", "title": "Fixed deposit rates", "steps": [
            {"slot": "who", "prompt": "Who is the deposit for?", "options": [
                _opt("General customer", "a general customer"), _opt("Senior citizen (60+)", "senior citizens")]},
            {"slot": "tenure", "prompt": "For how long?", "options": [
                _opt("6 months", "6 months"), _opt("1 year", "1 year"), _opt("2 years", "2 years"),
                _opt("3 years", "3 years"), _opt("5 years", "5 years")]}],
         "ask": "What is the FD interest rate for {who} for {tenure}?"},
        {"id": "savings", "title": "Open a savings account", "steps": [
            {"slot": "need", "prompt": "What would you like to know?", "options": [
                _opt("Documents needed", "Which documents do I need to open a savings account?"),
                _opt("Open online / video banking", "How can I open a savings account online with video banking?"),
                _opt("Minimum balance", "What is the minimum balance for AU savings accounts?"),
                _opt("Interest rates", "What are the savings account interest rates?")]}],
         "ask": "{need}"},
        {"id": "lost_card", "title": "Lost or stolen card", "steps": [
            {"slot": "card", "prompt": "Which card?", "options": [
                _opt("Debit card", "debit card"), _opt("Credit card", "credit card")]}],
         "ask": "My {card} is lost or stolen. How do I block it?"},
        {"id": "loans", "title": "Loans", "steps": [
            {"slot": "loan", "prompt": "Which loan?", "options": [
                _opt("Home loan", "home loan"), _opt("Car loan", "car loan"), _opt("Gold loan", "gold loan"),
                _opt("Business loan", "business loan")]},
            {"slot": "need", "prompt": "What would you like to know?", "options": [
                _opt("Eligibility", "eligibility"), _opt("Documents", "documents required"),
                _opt("Interest rate", "interest rate"), _opt("How to apply", "how to apply")]}],
         "ask": "What is the {need} for an AU {loan}?"},
    ],
    "hindi": [
        {"id": "fd", "title": "FD की ब्याज दरें", "steps": [
            {"slot": "who", "prompt": "जमा किसके लिए है?", "options": [
                _opt("सामान्य ग्राहक", "सामान्य ग्राहक"), _opt("वरिष्ठ नागरिक (60+)", "वरिष्ठ नागरिक")]},
            {"slot": "tenure", "prompt": "कितने समय के लिए?", "options": [
                _opt("6 महीने", "6 महीने"), _opt("1 साल", "1 साल"), _opt("2 साल", "2 साल"),
                _opt("3 साल", "3 साल"), _opt("5 साल", "5 साल")]}],
         "ask": "{who} के लिए {tenure} की FD पर ब्याज दर क्या है?"},
        {"id": "savings", "title": "बचत खाता खोलें", "steps": [
            {"slot": "need", "prompt": "आप क्या जानना चाहते हैं?", "options": [
                _opt("ज़रूरी दस्तावेज़", "बचत खाता खोलने के लिए कौन से दस्तावेज़ चाहिए?"),
                _opt("ऑनलाइन / वीडियो बैंकिंग से", "वीडियो बैंकिंग से ऑनलाइन बचत खाता कैसे खोलें?"),
                _opt("न्यूनतम बैलेंस", "AU बचत खातों में न्यूनतम बैलेंस कितना है?"),
                _opt("ब्याज दरें", "बचत खाते की ब्याज दरें क्या हैं?")]}],
         "ask": "{need}"},
        {"id": "lost_card", "title": "कार्ड खो गया / चोरी हो गया", "steps": [
            {"slot": "card", "prompt": "कौन सा कार्ड?", "options": [
                _opt("डेबिट कार्ड", "डेबिट कार्ड"), _opt("क्रेडिट कार्ड", "क्रेडिट कार्ड")]}],
         "ask": "मेरा {card} खो गया है या चोरी हो गया है। इसे ब्लॉक कैसे करूँ?"},
        {"id": "loans", "title": "लोन", "steps": [
            {"slot": "loan", "prompt": "कौन सा लोन?", "options": [
                _opt("होम लोन", "होम लोन"), _opt("कार लोन", "कार लोन"), _opt("गोल्ड लोन", "गोल्ड लोन"),
                _opt("बिज़नेस लोन", "बिज़नेस लोन")]},
            {"slot": "need", "prompt": "आप क्या जानना चाहते हैं?", "options": [
                _opt("पात्रता", "पात्रता"), _opt("दस्तावेज़", "ज़रूरी दस्तावेज़"),
                _opt("ब्याज दर", "ब्याज दर"), _opt("आवेदन कैसे करें", "आवेदन का तरीका")]}],
         "ask": "AU {loan} के लिए {need} क्या है?"},
    ],
    "hinglish": [
        {"id": "fd", "title": "FD interest rates", "steps": [
            {"slot": "who", "prompt": "Deposit kiske liye hai?", "options": [
                _opt("General customer", "general customer"), _opt("Senior citizen (60+)", "senior citizen")]},
            {"slot": "tenure", "prompt": "Kitne time ke liye?", "options": [
                _opt("6 mahine", "6 mahine"), _opt("1 saal", "1 saal"), _opt("2 saal", "2 saal"),
                _opt("3 saal", "3 saal"), _opt("5 saal", "5 saal")]}],
         "ask": "{who} ke liye {tenure} ki FD par interest rate kya hai?"},
        {"id": "savings", "title": "Savings account kholein", "steps": [
            {"slot": "need", "prompt": "Aap kya jaanna chahte hain?", "options": [
                _opt("Documents", "Savings account kholne ke liye kaun se documents chahiye?"),
                _opt("Online / video banking", "Video banking se online savings account kaise kholein?"),
                _opt("Minimum balance", "AU savings accounts mein minimum balance kitna hai?"),
                _opt("Interest rates", "Savings account ke interest rates kya hain?")]}],
         "ask": "{need}"},
        {"id": "lost_card", "title": "Card kho gaya / chori", "steps": [
            {"slot": "card", "prompt": "Kaunsa card?", "options": [
                _opt("Debit card", "debit card"), _opt("Credit card", "credit card")]}],
         "ask": "Mera {card} kho gaya hai ya chori ho gaya hai. Ise block kaise karein?"},
        {"id": "loans", "title": "Loans", "steps": [
            {"slot": "loan", "prompt": "Kaunsa loan?", "options": [
                _opt("Home loan", "home loan"), _opt("Car loan", "car loan"), _opt("Gold loan", "gold loan"),
                _opt("Business loan", "business loan")]},
            {"slot": "need", "prompt": "Aap kya jaanna chahte hain?", "options": [
                _opt("Eligibility", "eligibility"), _opt("Documents", "documents"),
                _opt("Interest rate", "interest rate"), _opt("Apply kaise karein", "apply karne ka tareeka")]}],
         "ask": "AU {loan} ke liye {need} kya hai?"},
    ],
}


def widget_config(language: str = "english", max_chars: int = 1500, voice: bool = False) -> dict:
    lang = language if language in STRINGS else "english"
    return {
        "language": lang,
        "languages": LANGUAGES,
        "strings": STRINGS[lang],
        "suggested": SUGGESTED[lang],
        "journeys": JOURNEYS[lang],
        "limits": {"max_chars": max_chars},
        # voice: True = the server converts speech (Whisper); False = the widget uses the browser's own recognition if any
        "features": {"voice": voice, "feedback": True, "journeys": True},
    }