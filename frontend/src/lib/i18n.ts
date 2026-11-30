export type SupportedLanguage = 'en' | 'hi' | 'te';

export interface Translations {
  nav: {
    brandSubtitle: string;
    home: string;
    consult: string;
    summary: string;
    careGuide: string;
    history: string;
    knowledge: string;
    settings: string;
    status: string;
    emergency: string;
    offline: string;
    menu: string;
    close: string;
  };
  home: {
    title: string;
    hearPrompt: string;
    tapToSpeak: string;
    listening: string;
    micActivePrompt: string;
    autoOffNotice: string;
    micProcessing: string;
    speakingVoice: string;
    turnOffMic: string;
    stopVoice: string;
    pipelineTitle: string;
    pipelineSubtitle: string;
    pipelineStages: string[];
    emergencyAlert: string;
    call112: string;
    symptomsIdentified: string;
    generatingVoice: string;
    replayVoice: string;
    listenVoice: string;
    citedSources: string;
    ragSourcesHeader: string;
    inputPlaceholder: string;
    send: string;
    autoVoiceOn: string;
    autoVoiceOff: string;
    newChat: string;
    summaryButton: string;
    downloadPdf: string;
    disclaimer: string;
    demoScenarios: string;
  };
  consult: {
    title: string;
    stepLabels: string[];
    homeButton: string;
    pause: string;
    resume: string;
    hideText: string;
    showText: string;
    repeat: string;
    sound: string;
    muted: string;
    slow: string;
    normal: string;
    fast: string;
    offlineWarning: string;
    pausedWarning: string;
    hiddenTranscriptNotice: string;
    hearLatest: string;
    evaluatingSafely: string;
    inputPlaceholder: string;
    send: string;
    stopSpeaking: string;
    clinicalIntake: string;
    consentGiven: string;
    awaitingConsent: string;
    patientLabel: string;
    ageGroupLabel: string;
    symptomsTitle: string;
    noSymptoms: string;
    edit: string;
    correctOnset: string;
    correctSeverity: string;
    correctDuration: string;
    save: string;
    cancel: string;
    summaryCareGuide: string;
    confirm: string;
    mapButton: string;
    openMaps: string;
    downloadPdf: string;
    fullSummary: string;
  };
  summary: {
    title: string;
    subtitle: string;
    newConsult: string;
    downloadPdf: string;
    print: string;
    patientDetails: string;
    relationship: string;
    ageGroup: string;
    language: string;
    sessionTime: string;
    reportedSymptoms: string;
    noSymptomsRecorded: string;
    triageAssessment: string;
    recommendedTier: string;
    urgencyLevel: string;
    clinicalReason: string;
    recommendedActions: string;
    immediateSteps: string;
    emergencyRedFlags: string;
    facilityGuide: string;
    doctorIntakeNotes: string;
    noNotes: string;
    disclaimer: string;
    dialEmergency: string;
  };
  navigation: {
    title: string;
    subtitle: string;
    searchPlaceholder: string;
    findFacilities: string;
    emergencyCallout: string;
    levelsTitle: string;
    levels: {
      tier: string;
      name: string;
      coverage: string;
      description: string;
      capabilities: string;
      whenToVisit: string;
    }[];
    emergencyContacts: string;
  };
  history: {
    title: string;
    subtitle: string;
    startNew: string;
    emptyTitle: string;
    emptyDesc: string;
    session: string;
    patient: string;
    viewDetails: string;
    downloadPdf: string;
  };
  awareness: {
    title: string;
    subtitle: string;
    searchPlaceholder: string;
    topicsCount: string;
    categories: {
      maternal: string;
      vector: string;
      emergency: string;
      pediatric: string;
      hygiene: string;
    };
    sourceCredibility: string;
  };
  settings: {
    title: string;
    subtitle: string;
    languageSection: string;
    languageDesc: string;
    voiceSection: string;
    speedLabel: string;
    llmSection: string;
    llmDesc: string;
    accessibilitySection: string;
    largeTextLabel: string;
    highContrastLabel: string;
    showTranscriptLabel: string;
    savedNotice: string;
  };
  status: {
    title: string;
    subtitle: string;
    refresh: string;
    engineMode: string;
    servicesStatus: string;
    safetyGuard: string;
    pipelineHealth: string;
    lastChecked: string;
  };
}

export const I18N: Record<SupportedLanguage, Translations> = {
  en: {
    nav: {
      brandSubtitle: 'Voice Healthcare Navigation',
      home: 'Home',
      consult: 'Consult',
      summary: 'Summary',
      careGuide: 'Care Guide',
      history: 'History',
      knowledge: 'Knowledge',
      settings: 'Settings',
      status: 'Status',
      emergency: '112 Emergency',
      offline: 'Network Disconnected — Confirmed details remain saved locally. Dial 112 or 108 for emergencies.',
      menu: 'Menu',
      close: 'Close',
    },
    home: {
      title: 'Tap mic and speak your health concern',
      hearPrompt: 'Hear Prompt',
      tapToSpeak: 'Tap to Speak',
      listening: 'Listening... Speak now',
      micActivePrompt: 'Mic ON • Listening',
      autoOffNotice: 'Auto-off in {s}s if silent',
      micProcessing: 'Agents processing... (Mic stays ON)',
      speakingVoice: 'Speaking response... (Mic resumes automatically)',
      turnOffMic: 'Turn Off Mic',
      stopVoice: 'Stop Voice',
      pipelineTitle: 'Multi-Agent & Agentic RAG Pipeline',
      pipelineSubtitle: 'Running Loop',
      pipelineStages: ['Voice STT', 'Safety Guard', 'Agentic RAG', 'Supervisor LLM', 'Safety Check', 'Voice TTS'],
      emergencyAlert: 'EMERGENCY DETECTED — Call 112 / 108 immediately',
      call112: 'Call 112',
      symptomsIdentified: 'Extracted Symptoms',
      generatingVoice: 'Generating voice response...',
      replayVoice: 'Replay voice',
      listenVoice: 'Listen in voice',
      citedSources: 'cited',
      ragSourcesHeader: 'Agentic RAG Sources:',
      inputPlaceholder: 'Or type your health question or symptoms...',
      send: 'Send',
      autoVoiceOn: 'Auto-Voice: ON',
      autoVoiceOff: 'Auto-Voice: OFF',
      newChat: 'New Voice Chat',
      summaryButton: 'Summary',
      downloadPdf: 'Download PDF',
      disclaimer: 'Not a medical diagnosis — guides you to safe healthcare navigation.',
      demoScenarios: 'Demo Scenarios',
    },
    consult: {
      title: 'Voice Consultation Studio',
      stepLabels: ['Consent', 'Patient', 'Symptoms', 'Clarify', 'Confirm', 'Care Plan'],
      homeButton: '← Home',
      pause: 'Pause',
      resume: 'Resume',
      hideText: 'Hide Text',
      showText: 'Show Text',
      repeat: 'Repeat',
      sound: 'Sound',
      muted: 'Muted',
      slow: '0.8x Slow',
      normal: '1.0x Normal',
      fast: '1.2x Fast',
      offlineWarning: 'You appear offline. Confirmed details remain saved locally. Emergency: dial 112 or 108.',
      pausedWarning: 'Consultation paused. Tap Resume in the header whenever ready.',
      hiddenTranscriptNotice: 'Written transcript hidden for voice-only mode. Tap Show Text in the header to view.',
      hearLatest: 'Hear Latest Question / Response',
      evaluatingSafely: 'Evaluating safely',
      inputPlaceholder: 'Tap mic to speak or type your symptoms here...',
      send: 'Send',
      stopSpeaking: 'Stop',
      clinicalIntake: 'Live Clinical Intake',
      consentGiven: 'Consent Given',
      awaitingConsent: 'Awaiting Consent',
      patientLabel: 'Patient',
      ageGroupLabel: 'Age Group',
      symptomsTitle: 'Extracted Symptoms',
      noSymptoms: 'Reported symptoms, onset, and severity will appear here automatically.',
      edit: 'Edit',
      correctOnset: 'Correct Onset',
      correctSeverity: 'Correct Severity',
      correctDuration: 'Correct Duration',
      save: 'Save',
      cancel: 'Cancel',
      summaryCareGuide: 'Summary & Care Guide',
      confirm: 'Confirm',
      mapButton: 'Map',
      openMaps: 'Open Nearby Facilities in Maps →',
      downloadPdf: 'Download PDF',
      fullSummary: 'Full Summary →',
    },
    summary: {
      title: 'Consultation Summary',
      subtitle: 'Doctor Intake & Facility Care Navigation Sheet',
      newConsult: 'New Consultation',
      downloadPdf: 'Download PDF',
      print: 'Print',
      patientDetails: 'Patient Information',
      relationship: 'Relationship',
      ageGroup: 'Age Group',
      language: 'Language',
      sessionTime: 'Consultation Time',
      reportedSymptoms: 'Reported Symptoms',
      noSymptomsRecorded: 'No specific symptoms recorded.',
      triageAssessment: 'Triage Assessment & Guidance',
      recommendedTier: 'Recommended Healthcare Tier',
      urgencyLevel: 'Urgency Level',
      clinicalReason: 'Clinical Triage Reason',
      recommendedActions: 'Recommended Action Steps',
      immediateSteps: 'Immediate Steps',
      emergencyRedFlags: 'Emergency Warning Signs',
      facilityGuide: 'Navigating to Nearby Facilities',
      doctorIntakeNotes: 'Clinical Intake Notes for Medical Officer',
      noNotes: 'No additional clinical intake notes recorded.',
      disclaimer: 'This document is a voice-assisted healthcare navigation intake summary, not a medical diagnosis or prescription. Always consult a qualified medical professional at your nearest PHC, CHC, or hospital.',
      dialEmergency: 'Call 112 / 108 for Medical Emergencies',
    },
    navigation: {
      title: 'Healthcare Navigation Guide',
      subtitle: 'Rural Healthcare Escalation Ladder — Where and When to Seek Care',
      searchPlaceholder: 'Enter Village, Mandal, or District PIN...',
      findFacilities: 'Find Facilities',
      emergencyCallout: 'In case of severe difficulty breathing, sudden chest pain, uncontrolled bleeding, or convulsions, dial 112 or 108 immediately.',
      levelsTitle: 'Standard Rural Healthcare Escalation Ladder',
      levels: [
        {
          tier: 'Tier 1',
          name: 'ASHA / Anganwadi Worker (Village Level)',
          coverage: 'Village (1,000 population)',
          description: 'First point of community contact for maternal care, immunization, basic ORS, and community health advice.',
          capabilities: 'Basic health education, rapid malaria/pregnancy tests, ORS, iron supplements, referral guidance.',
          whenToVisit: 'Mild fever, diarrhea in infants, prenatal checks, immunization schedules.',
        },
        {
          tier: 'Tier 2',
          name: 'Health & Wellness Centre / Sub-Center (SC)',
          coverage: '3,000 – 5,000 population (3-4 villages)',
          description: 'Staffed by Auxiliary Nurse Midwives (ANMs) and Community Health Officers (CHOs).',
          capabilities: '12 primary health services, maternal-child health, basic NCD screening (hypertension, diabetes), essential diagnostics.',
          whenToVisit: 'Persistent fever, wound dressing, regular blood pressure or sugar checkups, prenatal examinations.',
        },
        {
          tier: 'Tier 3',
          name: 'Primary Health Centre (PHC)',
          coverage: '20,000 – 30,000 population',
          description: 'First level with MBBS Medical Officers, 24/7 delivery services, and laboratory diagnostics.',
          capabilities: 'Doctor consultations, basic laboratory, minor surgery, pharmacy, national disease control programs.',
          whenToVisit: 'Unresolved symptoms lasting over 3 days, acute respiratory infections, moderate pain, lab tests.',
        },
        {
          tier: 'Tier 4',
          name: 'Community Health Centre (CHC)',
          coverage: '80,000 – 120,000 population (30-bed hospital)',
          description: 'Secondary care center with specialist doctors: Physician, Surgeon, Gynecologist, Pediatrician.',
          capabilities: 'Emergency obstetric care, minor & major surgeries, inpatient beds, X-ray, ECG, 24/7 ambulance link.',
          whenToVisit: 'Complicated deliveries, fractures, severe infections, specialized gynecological or pediatric care.',
        },
        {
          tier: 'Tier 5',
          name: 'Sub-Divisional & District Hospital',
          coverage: 'District-wide (100–500 beds)',
          description: 'Comprehensive secondary and tertiary referral hospital with advanced diagnostic and intensive care units.',
          capabilities: 'ICU, Blood Bank, CT scan, multi-specialty surgery, advanced trauma care, 24/7 emergency response.',
          whenToVisit: 'Severe trauma, head injuries, snakebite with envenomation, high-risk surgery, critical illness.',
        },
      ],
      emergencyContacts: 'Emergency Contacts: 112 (General Emergency), 108 (Ambulance), 104 (Health Helpline)',
    },
    history: {
      title: 'Consultation History',
      subtitle: 'Locally preserved voice consultations and health navigation records.',
      startNew: 'Start New Voice Consultation',
      emptyTitle: 'No Consultations Recorded Yet',
      emptyDesc: 'Once you speak with ArogyaVaani AI, your confidential navigation summaries will appear here.',
      session: 'Session',
      patient: 'Patient',
      viewDetails: 'View Summary',
      downloadPdf: 'Download PDF',
    },
    awareness: {
      title: 'Rural Health Knowledge & Preventive Care',
      subtitle: 'Verified guidelines based on WHO, MoHFW, and ICMR protocols.',
      searchPlaceholder: 'Search health guidelines (e.g. fever, dengue, snakebite, ORS)...',
      topicsCount: 'Curated Rural Health Protocols',
      categories: {
        maternal: 'Maternal & Child Health',
        vector: 'Vector-Borne Diseases',
        emergency: 'Emergency First Aid',
        pediatric: 'Child Nutrition & ORS',
        hygiene: 'Sanitation & Clean Water',
      },
      sourceCredibility: 'All guidance is aligned with Ministry of Health & Family Welfare (MoHFW) standards.',
    },
    settings: {
      title: 'Application Settings',
      subtitle: 'Personalize language, voice playback, and accessibility preferences.',
      languageSection: 'Primary Language',
      languageDesc: 'Choose your preferred language for spoken voice and displayed text.',
      voiceSection: 'Voice Output Speed',
      speedLabel: 'Speech Rate',
      llmSection: 'AI Intelligence Engine',
      llmDesc: 'Orchestrator engine powering LangGraph and multi-agent reasoning.',
      accessibilitySection: 'Accessibility Features',
      largeTextLabel: 'Large Text Mode',
      highContrastLabel: 'High Contrast Mode',
      showTranscriptLabel: 'Show Transcript by Default',
      savedNotice: 'Settings saved automatically to local device storage.',
    },
    status: {
      title: 'System & Agent Pipeline Status',
      subtitle: 'Live health monitor for multi-agent workflows, STT/TTS services, and Agentic RAG.',
      refresh: 'Refresh Status',
      engineMode: 'Operating Mode',
      servicesStatus: 'Connected Cloud AI Services',
      safetyGuard: 'Deterministic Clinical Safety Guard',
      pipelineHealth: 'LangGraph Multi-Agent Architecture',
      lastChecked: 'Last status check',
    },
  },
  hi: {
    nav: {
      brandSubtitle: 'आवाज-आधारित स्वास्थ्य मार्गदर्शन',
      home: 'होम',
      consult: 'परामर्श',
      summary: 'सारांश',
      careGuide: 'मार्गदर्शन',
      history: 'इतिहास',
      knowledge: 'स्वास्थ्य ज्ञान',
      settings: 'सेटिंग्स',
      status: 'स्थिति',
      emergency: '112 आपातकालीन',
      offline: 'नेटवर्क डिस्कनेक्ट — पुष्टि विवरण सुरक्षित हैं। आपातकाल में 112 या 108 डायल करें।',
      menu: 'मेनू',
      close: 'बंद करें',
    },
    home: {
      title: 'माइक दबाएं और अपनी स्वास्थ्य समस्या बोलें',
      hearPrompt: 'निर्देश सुनें',
      tapToSpeak: 'बोलने के लिए दबाएं',
      listening: 'सुन रहा हूँ... अब बोलें',
      micActivePrompt: 'माइक चालू • सुन रहा है',
      autoOffNotice: '{s} सेकंड शांत रहने पर स्वतः बंद',
      micProcessing: 'एजेंट्स प्रक्रिया में... (माइक चालू है)',
      speakingVoice: 'आवाज में उत्तर... (माइक स्वतः फिर शुरू होगा)',
      turnOffMic: 'माइक बंद करें',
      stopVoice: 'आवाज रोकें',
      pipelineTitle: 'मल्टी-एजेंट और एजेंटिक RAG पाइपलाइन',
      pipelineSubtitle: 'प्रक्रिया चालू है',
      pipelineStages: ['वॉइस STT', 'सुरक्षा गार्ड', 'एजेंटिक RAG', 'सुपरवाइजर LLM', 'सुरक्षा जांच', 'वॉइस TTS'],
      emergencyAlert: 'आपातकाल का पता चला — तुरंत 112 / 108 पर कॉल करें',
      call112: '112 पर कॉल करें',
      symptomsIdentified: 'पहचाने गए लक्षण',
      generatingVoice: 'आवाज उत्तर तैयार हो रहा है...',
      replayVoice: 'दोबारा सुनें',
      listenVoice: 'आवाज में सुनें',
      citedSources: 'प्रमाणित स्रोत',
      ragSourcesHeader: 'एजेंटिक RAG नैदानिक संदर्भ:',
      inputPlaceholder: 'या अपने लक्षण यहाँ टाइप करें...',
      send: 'भेजें',
      autoVoiceOn: 'ऑटो-वॉयस: चालू',
      autoVoiceOff: 'ऑटो-वॉयस: बंद',
      newChat: 'नई बातचीत',
      summaryButton: 'सारांश',
      downloadPdf: 'PDF डाउनलोड',
      disclaimer: 'यह चिकित्सकीय निदान नहीं है — केवल उचित देखभाल का मार्गदर्शन है।',
      demoScenarios: 'डेमो परिदृश्य',
    },
    consult: {
      title: 'वॉयस परामर्श स्टूडियो',
      stepLabels: ['सहमति', 'मरीज', 'लक्षण', 'स्पष्टीकरण', 'पुष्टि', 'देखभाल योजना'],
      homeButton: '← होम',
      pause: 'रोकें',
      resume: 'शुरू करें',
      hideText: 'टेक्स्ट छिपाएं',
      showText: 'टेक्स्ट दिखाएं',
      repeat: 'दोहराएं',
      sound: 'आवाज',
      muted: 'म्यूट',
      slow: '0.8x धीमा',
      normal: '1.0x सामान्य',
      fast: '1.2x तेज',
      offlineWarning: 'आप ऑफलाइन प्रतीत होते हैं। डेटा स्थानीय रूप से सुरक्षित है। आपातकाल: 112 या 108 डायल करें।',
      pausedWarning: 'परामर्श रोक दिया गया है। जब तैयार हों तो हेडर में शुरू करें दबाएं।',
      hiddenTranscriptNotice: 'केवल-आवाज मोड के लिए लिखित पाठ छिपा है। देखने के लिए टेक्स्ट दिखाएं दबाएं।',
      hearLatest: 'ताजा प्रश्न / उत्तर सुनें',
      evaluatingSafely: 'सुरक्षित मूल्यांकन जारी है',
      inputPlaceholder: 'माइक दबाकर बोलें या यहाँ अपने लक्षण लिखें...',
      send: 'भेजें',
      stopSpeaking: 'रोकें',
      clinicalIntake: 'लाइव क्लिनिकल इनटेक',
      consentGiven: 'सहमति प्राप्त',
      awaitingConsent: 'सहमति प्रतीक्षित',
      patientLabel: 'मरीज',
      ageGroupLabel: 'आयु वर्ग',
      symptomsTitle: 'पहचाने गए लक्षण',
      noSymptoms: 'बताए गए लक्षण, शुरुआत और गंभीरता यहाँ स्वतः दिखाई देंगे।',
      edit: 'बदलें',
      correctOnset: 'शुरुआत सुधारें',
      correctSeverity: 'गंभीरता सुधारें',
      correctDuration: 'अवधि सुधारें',
      save: 'सुरक्षित करें',
      cancel: 'रद्द करें',
      summaryCareGuide: 'सारांश व मार्गदर्शन',
      confirm: 'पुष्टि करें',
      mapButton: 'मैप',
      openMaps: 'निकटतम स्वास्थ्य केंद्र मैप में देखें →',
      downloadPdf: 'PDF डाउनलोड',
      fullSummary: 'पूर्ण सारांश →',
    },
    summary: {
      title: 'परामर्श सारांश',
      subtitle: 'डॉक्टर इनटेक और स्वास्थ्य केंद्र मार्गदर्शन पत्र',
      newConsult: 'नया परामर्श',
      downloadPdf: 'PDF डाउनलोड करें',
      print: 'प्रिंट करें',
      patientDetails: 'मरीज का विवरण',
      relationship: 'सम्बन्ध',
      ageGroup: 'आयु वर्ग',
      language: 'भाषा',
      sessionTime: 'परामर्श का समय',
      reportedSymptoms: 'दर्ज लक्षण',
      noSymptomsRecorded: 'कोई विशेष लक्षण दर्ज नहीं हैं।',
      triageAssessment: 'ट्राइएज मूल्यांकन और मार्गदर्शन',
      recommendedTier: 'सुझाया गया स्वास्थ्य स्तर',
      urgencyLevel: 'तात्कालिकता का स्तर',
      clinicalReason: 'नैदानिक कारण',
      recommendedActions: 'सुझाए गए आवश्यक कदम',
      immediateSteps: 'तत्काल कदम',
      emergencyRedFlags: 'खतरे के संकेत (रेड फ्लैग्स)',
      facilityGuide: 'निकटतम स्वास्थ्य सुविधा तक पहुंचना',
      doctorIntakeNotes: 'चिकित्सा अधिकारी हेतु इनटेक नोट्स',
      noNotes: 'कोई अतिरिक्त क्लिनिकल नोट्स दर्ज नहीं हैं।',
      disclaimer: 'यह दस्तावेज़ आवाज-सहायता प्राप्त स्वास्थ्य मार्गदर्शन इनटेक सारांश है, कोई मेडिकल पर्चा नहीं है। निकटतम PHC, CHC या अस्पताल में डॉक्टर से परामर्श लें।',
      dialEmergency: 'चिकित्सा आपातकाल के लिए 112 / 108 डायल करें',
    },
    navigation: {
      title: 'स्वास्थ्य सुविधा मार्गदर्शन',
      subtitle: 'ग्रामीण स्वास्थ्य सीढ़ी — कब और किस स्तर पर जाएं',
      searchPlaceholder: 'गाँव, ब्लॉक या पिन कोड दर्ज करें...',
      findFacilities: 'सुविधाएं खोजें',
      emergencyCallout: 'सांस लेने में अत्यधिक कठिनाई, सीने में तेज दर्द या बेहोशी की स्थिति में तुरंत 112 या 108 डायल करें।',
      levelsTitle: 'मानक ग्रामीण स्वास्थ्य सुविधा सोपान',
      levels: [
        {
          tier: 'स्तर 1',
          name: 'आशा / आंगनवाड़ी कार्यकर्ता (ग्राम स्तर)',
          coverage: 'गाँव (1,000 आबादी)',
          description: 'मातृ स्वास्थ्य, टीकाकरण, ओआरएस और प्राथमिक स्वास्थ्य सलाह का पहला बिंदु।',
          capabilities: 'स्वास्थ्य शिक्षा, त्वरित मलेरिया/गर्भावस्था परीक्षण, ओआरएस, आयरन गोलियां।',
          whenToVisit: 'हल्का बुखार, शिशुओं में दस्त, गर्भावस्था की प्राथमिक जांच, टीकाकरण।',
        },
        {
          tier: 'स्तर 2',
          name: 'आरोग्य मंदिर / उप-स्वास्थ्य केंद्र (SC)',
          coverage: '3,000 – 5,000 आबादी (3-4 गाँव)',
          description: 'एएनएम (ANM) और सामुदायिक स्वास्थ्य अधिकारी (CHO) द्वारा संचालित।',
          capabilities: '12 प्राथमिक सेवाएं, मातृ-शिशु देखभाल, बीपी और शुगर जांच, जरूरी दवाइयां।',
          whenToVisit: 'लगातार बुखार, घाव की मरहम पट्टी, नियमित बीपी या शुगर जांच।',
        },
        {
          tier: 'स्तर 3',
          name: 'प्राथमिक स्वास्थ्य केंद्र (PHC)',
          coverage: '20,000 – 30,000 आबादी',
          description: 'एमबीबीएस डॉक्टर, 24/7 प्रसव सेवा और प्राथमिक जांच लैब से युक्त।',
          capabilities: 'डॉक्टर परामर्श, जरूरी खून जांच, प्राथमिक सर्जरी, मुफ्त फार्मेसी।',
          whenToVisit: '3 दिन से अधिक का बुखार, सांस के संक्रमण, गंभीर दर्द, लैब टेस्ट।',
        },
        {
          tier: 'स्तर 4',
          name: 'सामुदायिक स्वास्थ्य केंद्र (CHC)',
          coverage: '80,000 – 120,000 आबादी (30 बिस्तरों का अस्पताल)',
          description: 'विशेषज्ञ डॉक्टर: फिजिशियन, सर्जन, स्त्री रोग व बाल रोग विशेषज्ञ।',
          capabilities: 'आपातकालीन प्रसव, सर्जरी, इनडोर वार्ड, एक्स-रे, ईसीजी, 24/7 एम्बुलेंस।',
          whenToVisit: 'जटिल प्रसव, फ्रैक्चर, गंभीर संक्रमण, विशेषज्ञ डॉक्टर की सलाह।',
        },
        {
          tier: 'स्तर 5',
          name: 'जिला अस्पताल (District Hospital)',
          coverage: 'जिला स्तरीय (100–500 बिस्तर)',
          description: 'पूर्ण सुविधायुक्त रेफरल अस्पताल, गहन चिकित्सा इकाई (ICU) और विशेषज्ञ उपचार।',
          capabilities: 'आईसीयू, ब्लड बैंक, सीटी स्कैन, बड़ी सर्जरी, गंभीर आघात व आपातकालीन इकाई।',
          whenToVisit: 'गंभीर दुर्घटना, सर्पदंश, हृदय संबंधी आपात स्थिति, गंभीर बीमारी।',
        },
      ],
      emergencyContacts: 'आपातकालीन संपर्क: 112 (राष्ट्रीय आपातकाल), 108 (एम्बुलेंस), 104 (स्वास्थ्य परामर्श हेल्पलाइन)',
    },
    history: {
      title: 'परामर्श इतिहास',
      subtitle: 'स्थानीय रूप से सुरक्षित आवाज परामर्श व स्वास्थ्य मार्गदर्शन रिकॉर्ड।',
      startNew: 'नया आवाज परामर्श शुरू करें',
      emptyTitle: 'अभी तक कोई परामर्श रिकॉर्ड नहीं है',
      emptyDesc: 'जैसे ही आप आरोग्यवाणी AI से बात करेंगे, आपके गोपनीय सारांश यहाँ दिखने लगेंगे।',
      session: 'सत्र',
      patient: 'मरीज',
      viewDetails: 'सारांश देखें',
      downloadPdf: 'PDF डाउनलोड करें',
    },
    awareness: {
      title: 'ग्रामीण स्वास्थ्य ज्ञान और रोकथाम',
      subtitle: 'WHO, MoHFW और ICMR प्रोटोकॉल पर आधारित सत्यापित स्वास्थ्य दिशानिर्देश।',
      searchPlaceholder: 'स्वास्थ्य विषय खोजें (बुखार, डेंगू, सर्पदंश, ओआरएस)...',
      topicsCount: 'सत्यापित ग्रामीण स्वास्थ्य प्रोटोकॉल',
      categories: {
        maternal: 'मातृ एवं शिशु स्वास्थ्य',
        vector: 'मच्छर व कीट जनित रोग',
        emergency: 'आपातकालीन प्राथमिक उपचार',
        pediatric: 'शिशु पोषण व ओआरएस',
        hygiene: 'स्वच्छता व पेयजल',
      },
      sourceCredibility: 'सभी मार्गदर्शन स्वास्थ्य एवं परिवार कल्याण मंत्रालय (MoHFW) मानकों के अनुरूप हैं।',
    },
    settings: {
      title: 'ऐप सेटिंग्स',
      subtitle: 'अपनी भाषा, आवाज की गति और पहुंच योग्यताओं को अनुकूलित करें।',
      languageSection: 'प्राथमिक भाषा',
      languageDesc: 'बोली जाने वाली आवाज और स्क्रीन पर दिखने वाले टेक्स्ट हेतु भाषा चुनें।',
      voiceSection: 'आवाज बोलने की गति',
      speedLabel: 'ध्वनि गति',
      llmSection: 'AI बुद्धिमत्ता इंजन',
      llmDesc: 'मल्टी-एजेंट और लैंगग्राफ कार्यप्रणाली संचालित करने वाला इंजन।',
      accessibilitySection: 'सुलभता सुविधाएं',
      largeTextLabel: 'बड़ा टेक्स्ट मोड',
      highContrastLabel: 'उच्च कंट्रास्ट मोड',
      showTranscriptLabel: 'हमेशा लिखित टेक्स्ट दिखाएं',
      savedNotice: 'सेटिंग्स आपके डिवाइस पर स्वतः सुरक्षित हो गई हैं।',
    },
    status: {
      title: 'सिस्टम व AI एजेंट स्थिति',
      subtitle: 'मल्टी-एजेंट वर्कफ़्लो, वॉयस STT/TTS और एजेंटिक RAG का लाइव स्वास्थ्य मॉनिटर।',
      refresh: 'स्थिति रिफ्रेश करें',
      engineMode: 'कार्यप्रणाली मोड',
      servicesStatus: 'सक्रिय क्लाउड AI सेवाएं',
      safetyGuard: 'क्लिनिकल सुरक्षा फ़िल्टर',
      pipelineHealth: 'LangGraph मल्टी-एजेंट संरचना',
      lastChecked: 'अंतिम जांच समय',
    },
  },
  te: {
    nav: {
      brandSubtitle: 'వాయిస్ ఆరోగ్య సంరక్షణ మార్గదర్శి',
      home: 'హోమ్',
      consult: 'సంప్రదింపు',
      summary: 'సారాంశం',
      careGuide: 'మార్గదర్శి',
      history: 'చరిత్ర',
      knowledge: 'ఆరోగ్య పరిజ్ఞానం',
      settings: 'సెట్టింగ్‌లు',
      status: 'స్థితి',
      emergency: '112 అత్యవసరం',
      offline: 'నెట్‌వర్క్ డిస్‌కనెక్ట్ అయింది — సమాచారం భద్రపరచబడింది. అత్యవసరానికి 112 లేదా 108 కి కాల్ చేయండి.',
      menu: 'మెనూ',
      close: 'మూసివేయి',
    },
    home: {
      title: 'మైక్ నొక్కి మీ ఆరోగ్య సమస్యను చెప్పండి',
      hearPrompt: 'సూచన వినండి',
      tapToSpeak: 'మాట్లాడటానికి నొక్కండి',
      listening: 'వింటున్నాను... ఇప్పుడు మాట్లాడండి',
      micActivePrompt: 'మైక్ ఆన్ • వింటుంది',
      autoOffNotice: '{s} సెకన్లు నిశ్శబ్దంగా ఉంటే ఆటో-ఆఫ్',
      micProcessing: 'ఏజెంట్లు ప్రాసెస్ చేస్తున్నారు... (మైక్ ఆన్ లో ఉంది)',
      speakingVoice: 'వాయిస్ సమాధానం ఇస్తోంది... (మైక్ మళ్ళీ ఆన్ అవుతుంది)',
      turnOffMic: 'మైక్ ఆఫ్ చేయండి',
      stopVoice: 'వాయిస్ ఆపండి',
      pipelineTitle: 'మల్టీ-ఏజెంట్ & ఏజెంటిక్ RAG పైప్‌లైన్',
      pipelineSubtitle: 'పైప్‌లైన్ నడుస్తోంది',
      pipelineStages: ['వాయిస్ STT', 'భద్రతా గార్డ్', 'ఏజెంటిక్ RAG', 'సూపర్‌వైజర్ LLM', 'భద్రతా తనిఖీ', 'వాయిస్ TTS'],
      emergencyAlert: 'అత్యవసర పరిస్థితి గుర్తించబడింది — వెంటనే 112 / 108 కి కాల్ చేయండి',
      call112: '112 కి కాల్ చేయండి',
      symptomsIdentified: 'గుర్తించబడిన లక్షణాలు',
      generatingVoice: 'వాయిస్ సమాధానం తయారవుతోంది...',
      replayVoice: 'మళ్ళీ వినండి',
      listenVoice: 'వాయిస్‌లో వినండి',
      citedSources: 'క్లినికల్ ఆధారాలు',
      ragSourcesHeader: 'ఏజెంటిక్ RAG క్లినికల్ ఆధారాలు:',
      inputPlaceholder: 'లేదా మీ లక్షణాలు ఇక్కడ టైప్ చేయండి...',
      send: 'పంపండి',
      autoVoiceOn: 'ఆటో-వాయిస్: ఆన్',
      autoVoiceOff: 'ఆటో-వాయిస్: ఆఫ్',
      newChat: 'కొత్త సంభాషణ',
      summaryButton: 'సారాంశం',
      downloadPdf: 'PDF డౌన్‌లోడ్',
      disclaimer: 'ఇది వైద్య నిర్ధారణ కాదు — సురక్షితమైన వైద్య సంరక్షణకు మార్గదర్శకం మాత్రమే.',
      demoScenarios: 'డెమో దృశ్యాలు',
    },
    consult: {
      title: 'వాయిస్ సంప్రదింపు స్టూడియో',
      stepLabels: ['సమ్మతి', 'రోగి', 'లక్షణాలు', 'స్పష్టత', 'నిర్ధారణ', 'సంరక్షణ ప్రణాళిక'],
      homeButton: '← హోమ్',
      pause: 'తాత్కాలికంగా ఆపు',
      resume: 'పునఃప్రారంభించు',
      hideText: 'వచనం దాచు',
      showText: 'వచనం చూపు',
      repeat: 'మళ్ళీ విను',
      sound: 'ధ్వని',
      muted: 'మ్యూట్',
      slow: '0.8x నెమ్మది',
      normal: '1.0x సాధారణ',
      fast: '1.2x వేగం',
      offlineWarning: 'మీరు ఆఫ్‌లైన్‌లో ఉన్నారు. సమాచారం లోకల్‌గా భద్రపరచబడింది. అత్యవసరం: 112 లేదా 108 కి కాల్ చేయండి.',
      pausedWarning: 'సంప్రదింపు తాత్కాలికంగా ఆపబడింది. సిద్ధంగా ఉన్నప్పుడు పునఃప్రారంభించు నొక్కండి.',
      hiddenTranscriptNotice: 'వాయిస్-మాత్రమే మోడ్ కోసం లిఖిత పాఠం దాచబడింది. చూడటానికి వచనం చూపు నొక్కండి.',
      hearLatest: 'తాజా ప్రశ్న / సమాధానం వినండి',
      evaluatingSafely: 'సురక్షిత పరిశీలన జరుగుతోంది',
      inputPlaceholder: 'మైక్ నొక్కి మాట్లాడండి లేదా మీ లక్షణాలు ఇక్కడ రాయండి...',
      send: 'పంపండి',
      stopSpeaking: 'ఆపు',
      clinicalIntake: 'లైవ్ క్లినికల్ ఇన్‌టేక్',
      consentGiven: 'సమ్మతి ఇవ్వబడింది',
      awaitingConsent: 'సమ్మతి కోసం ఎదురుచూస్తోంది',
      patientLabel: 'రోగి',
      ageGroupLabel: 'వయస్సు వర్గం',
      symptomsTitle: 'గుర్తించబడిన లక్షణాలు',
      noSymptoms: 'చెప్పబడిన లక్షణాలు, ప్రారంభ సమయం మరియు తీవ్రత ఇక్కడ కనిపిస్తాయి.',
      edit: 'సవరించు',
      correctOnset: 'ప్రారంభం మార్చు',
      correctSeverity: 'తీవ్రత మార్చు',
      correctDuration: 'వ్యవధి మార్చు',
      save: 'సేవ్ చేయండి',
      cancel: 'రద్దు చేయి',
      summaryCareGuide: 'సారాంశం & మార్గదర్శి',
      confirm: 'నిర్ధారించు',
      mapButton: 'మ్యాప్',
      openMaps: 'సమీప ఆసుపత్రులు మ్యాప్స్‌లో చూడండి →',
      downloadPdf: 'PDF డౌన్‌లోడ్',
      fullSummary: 'పూర్తి సారాంశం →',
    },
    summary: {
      title: 'సంప్రదింపు సారాంశం',
      subtitle: 'డాక్టర్ ఇన్‌టేక్ మరియు ఆరోగ్య కేంద్ర మార్గదర్శక పత్రం',
      newConsult: 'కొత్త సంప్రదింపు',
      downloadPdf: 'PDF డౌన్‌లోడ్',
      print: 'ప్రింట్',
      patientDetails: 'రోగి వివరాలు',
      relationship: 'సంబంధం',
      ageGroup: 'వయస్సు వర్గం',
      language: 'భాష',
      sessionTime: 'సంప్రదింపు సమయం',
      reportedSymptoms: 'నమోదైన లక్షణాలు',
      noSymptomsRecorded: 'ప్రత్యేక లక్షణాలు నమోదు కాలేదు.',
      triageAssessment: 'ట్రయాజ్ మూల్యాంకనం & మార్గదర్శకత్వం',
      recommendedTier: 'సిఫార్సు చేయబడిన ఆరోగ్య కేంద్రం',
      urgencyLevel: 'తీవ్రత / అత్యవసర స్థాయి',
      clinicalReason: 'వైద్యపరమైన కారణం',
      recommendedActions: 'తీసుకోవలసిన ముఖ్యమైన చర్యలు',
      immediateSteps: 'తక్షణ చర్యలు',
      emergencyRedFlags: 'ప్రమాద సూచనలు (రెడ్ ఫ్లాగ్స్)',
      facilityGuide: 'సమీప ఆసుపత్రికి వెళ్ళే విధానం',
      doctorIntakeNotes: 'వైద్య అధికారి కోసం క్లినికల్ నోట్స్',
      noNotes: 'అదనపు క్లినికల్ నోట్స్ ఏవీ నమోదు కాలేదు.',
      disclaimer: 'ఈ పత్రం వాయిస్ సహాయక ఆరోగ్య మార్గదర్శక పత్రం మాత్రమే, వైద్య ప్రిస్క్రిప్షన్ కాదు. మీ సమీప PHC, CHC లేదా ఆసుపత్రిలోని వైద్యుడిని సంప్రదించండి.',
      dialEmergency: 'వైద్య అత్యవసరాల కోసం 112 / 108 కి కాల్ చేయండి',
    },
    navigation: {
      title: 'ఆరోగ్య సంరక్షణ మార్గదర్శి',
      subtitle: 'గ్రామీణ ఆరోగ్య సోపానం — ఎప్పుడు ఎక్కడికి వెళ్ళాలి?',
      searchPlaceholder: 'గ్రామం, మండలం లేదా పిన్ కోడ్ నమోదు చేయండి...',
      findFacilities: 'కేంద్రాలను వెతకండి',
      emergencyCallout: 'తీవ్రమైన శ్వాస తీసుకోవడంలో ఇబ్బంది, గుండె నొప్పి లేదా అపస్మారక స్థితిలో వెంటనే 112 లేదా 108 కి కాల్ చేయండి.',
      levelsTitle: 'ప్రామాణిక గ్రామీణ ఆరోగ్య కేంద్ర సోపానం',
      levels: [
        {
          tier: 'స్థాయి 1',
          name: 'ఆశా / అంగన్‌వాడీ కార్యకర్త (గ్రామ స్థాయి)',
          coverage: 'గ్రామం (1,000 జనాభా)',
          description: 'మాతా-శిశు సంరక్షణ, టీకాలు, ప్రాథమిక ఓఆర్‌ఎస్ మరియు ఆరోగ్య సలహాల మొదటి కేంద్రం.',
          capabilities: 'ఆరోగ్య విద్య, మలేరియా/గర్భధారణ పరీక్షలు, ఓఆర్‌ఎస్, ఐరన్ మాత్రలు.',
          whenToVisit: 'సాధారణ జ్వరం, శిశువులలో విరేచనాలు, గర్భధారణ ప్రాథమిక పరీక్షలు, టీకాలు.',
        },
        {
          tier: 'స్థాయి 2',
          name: 'ఆరోగ్య ఉప-కేంద్రం / వెల్‌నెస్ సెంటర్ (SC)',
          coverage: '3,000 – 5,000 జనాభా (3-4 గ్రామాలు)',
          description: 'ఏఎన్‌ఎం (ANM) మరియు కమ్యూనిటీ హెల్త్ ఆఫీసర్ (CHO) ఆధ్వర్యంలో నడుస్తుంది.',
          capabilities: '12 రకాల ప్రాథమిక సేవలు, తల్లి-బిడ్డ సంరక్షణ, బీపీ, షుగర్ పరీక్షలు, మందులు.',
          whenToVisit: 'తగ్గని జ్వరం, గాయాల కట్లు, సాధారణ బీపీ లేదా షుగర్ తనిఖీలు.',
        },
        {
          tier: 'స్థాయి 3',
          name: 'ప్రాథమిక ఆరోగ్య కేంద్రం (PHC)',
          coverage: '20,000 – 30,000 జనాభా',
          description: 'ఎంబీబీఎస్ డాక్టర్, 24/7 ప్రసవ సౌకర్యాలు మరియు డయాగ్నోస్టిక్ ల్యాబ్.',
          capabilities: 'డాక్టర్ సంప్రదింపులు, రక్త పరీక్షలు, చిన్న శస్త్రచికిత్సలు, ఉచిత మందులు.',
          whenToVisit: '3 రోజులకు పైగా జ్వరం, శ్వాసకోశ ఇన్ఫెక్షన్లు, తీవ్రమైన నొప్పులు, ల్యాబ్ పరీక్షలు.',
        },
        {
          tier: 'స్థాయి 4',
          name: 'సామాజిక ఆరోగ్య కేంద్రం (CHC)',
          coverage: '80,000 – 120,000 జనాభా (30 పడకల ఆసుపత్రి)',
          description: 'నిపుణులైన వైద్యులు: ఫిజీషియన్, సర్జన్, స్త్రీ మరియు పిల్లల వైద్య నిపుణులు.',
          capabilities: 'అత్యవసర ప్రసవాలు, శస్త్రచికిత్సలు, ఇన్‌పేషెంట్ వార్డులు, ఎక్స్-రే, ఈసీజీ, అంబులెన్స్.',
          whenToVisit: 'క్లిష్టమైన ప్రసవాలు, ఎముకల విరుపులు, తీవ్రమైన వ్యాధులు, నిపుణుల సలహాలు.',
        },
        {
          tier: 'స్థాయి 5',
          name: 'జిల్లా ప్రధాన ఆసుపత్రి (District Hospital)',
          coverage: 'జిల్లా స్థాయి (100–500 పడకలు)',
          description: 'పూర్తి స్థాయి రిఫరల్ ఆసుపత్రి, ఐసీయూ (ICU) మరియు అత్యాధునిక శస్త్రచికిత్సలు.',
          capabilities: 'ఐసీయూ, బ్లడ్ బ్యాంక్, సీటీ స్కాన్, పెద్ద ఆపరేషన్లు, తీవ్ర గాయాల చికిత్స కేంద్రం.',
          whenToVisit: 'తీవ్ర ప్రమాదాలు, పాముకాటు విషం, గుండె జబ్బుల అత్యవసరాలు, విషమ పరిస్థితులు.',
        },
      ],
      emergencyContacts: 'అత్యవసర నంబర్లు: 112 (జాతీయ అత్యవసరం), 108 (అంబులెన్స్), 104 (ఆరోగ్య సలహా హెల్ప్‌లైన్)',
    },
    history: {
      title: 'సంప్రదింపు చరిత్ర',
      subtitle: 'స్థానికంగా భద్రపరచబడిన వాయిస్ సంప్రదింపులు మరియు ఆరోగ్య రికార్డులు.',
      startNew: 'కొత్త వాయిస్ సంప్రదింపు ప్రారంభించండి',
      emptyTitle: 'ఇంకా సంప్రదింపులు నమోదు కాలేదు',
      emptyDesc: 'మీరు ఆరోగ్యవాణి AIతో మాట్లాడిన తర్వాత, మీ గోప్యమైన సారాంశాలు ఇక్కడ కనిపిస్తాయి.',
      session: 'సెషన్',
      patient: 'రోగి',
      viewDetails: 'సారాంశం చూడండి',
      downloadPdf: 'PDF డౌన్‌లోడ్ చేయండి',
    },
    awareness: {
      title: 'గ్రామీణ ఆరోగ్య పరిజ్ఞానం & నివారణ సంరక్షణ',
      subtitle: 'WHO, MoHFW మరియు ICMR నిబంధనలపై ఆధారపడిన ధృవీకరించబడిన మార్గదర్శకాలు.',
      searchPlaceholder: 'ఆరోగ్య మార్గదర్శకాలను వెతకండి (జ్వరం, డెంగ్యూ, పాముకాటు, ఓఆర్‌ఎస్)...',
      topicsCount: 'గ్రామీణ ఆరోగ్య మార్గదర్శకాలు',
      categories: {
        maternal: 'మాతా & శిశు ఆరోగ్యం',
        vector: 'కీటక జనిత వ్యాధులు',
        emergency: 'అత్యవసర ప్రథమ చికిత్స',
        pediatric: 'శిశు పోషణ & ఓఆర్‌ఎస్',
        hygiene: 'పరిశుభ్రత & సురక్షిత నీరు',
      },
      sourceCredibility: 'అన్ని మార్గదర్శకాలు ఆరోగ్య & కుటుంబ సంక్షేమ మంత్రిత్వ శాఖ (MoHFW) ప్రమాణాలకు అనుగుణంగా ఉంటాయి.',
    },
    settings: {
      title: 'అప్లికేషన్ సెట్టింగ్‌లు',
      subtitle: 'భాష, వాయిస్ ప్లేబ్యాక్ మరియు ప్రాప్యత ప్రాధాన్యతలను అనుకూలీకరించండి.',
      languageSection: 'ప్రాథమిక భాష',
      languageDesc: 'వాయిస్ మరియు టెక్స్ట్ కోసం మీకు కావలసిన భాషను ఎంచుకోండి.',
      voiceSection: 'వాయిస్ వేగం',
      speedLabel: 'మాట్లాడే వేగం',
      llmSection: 'AI ఇంటెలిజెన్స్ ఇంజిన్',
      llmDesc: 'LangGraph మరియు మల్టీ-ఏజెంట్ విశ్లేషణను నడిపించే ఆర్కెస్ట్రేటర్ ఇంజిన్.',
      accessibilitySection: 'ప్రాప్యత ఫీచర్లు',
      largeTextLabel: 'పెద్ద అక్షరాల మోడ్',
      highContrastLabel: 'హై కాంట్రాస్ట్ మోడ్',
      showTranscriptLabel: 'వచనం ఎల్లప్పుడూ చూపు',
      savedNotice: 'సెట్టింగ్‌లు పరికరంలో ఆటోమేటిక్‌గా సేవ్ చేయబడ్డాయి.',
    },
    status: {
      title: 'సిస్టమ్ & ఏజెంట్ పైప్‌లైన్ స్థితి',
      subtitle: 'మల్టీ-ఏజెంట్ వర్క్‌ఫ్లోలు, STT/TTS సేవలు మరియు ఏజెంటిక్ RAG ప్రత్యక్ష స్థితి మానిటర్.',
      refresh: 'స్థితిని రిఫ్రెష్ చేయండి',
      engineMode: 'ఆపరేటింగ్ మోడ్',
      servicesStatus: 'కనెక్ట్ చేయబడిన క్లౌడ్ AI సేవలు',
      safetyGuard: 'క్లినికల్ సేఫ్టీ గార్డ్',
      pipelineHealth: 'LangGraph మల్టీ-ఏజెంట్ ఆర్కిటెక్చర్',
      lastChecked: 'చివరి తనిఖీ సమయం',
    },
  },
};

export function getTranslations(lang: SupportedLanguage = 'en'): Translations {
  return I18N[lang] || I18N.en;
}
