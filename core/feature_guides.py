"""
Bilingual (English & Bangla) Feature Guides & Presenter Suggestions.
Beginner Note: Ei dictionary te prottek page er jonno English ar Bangla guideline rakha hoyeche,
jaate Sir ke viva/demo te feature ta sohoje explain kora jay.
"""

FEATURE_GUIDES = {
    'overview': {
        'en': {
            'title': 'Dashboard Guide — How VoteDin Works',
            'summary': 'All numbers on this dashboard come from real SQLite queries and auto-refresh every 30 seconds.',
            'points': [
                'Start by clicking "Create Election" to set up a new Draft election.',
                'Review "Pending Voter Approvals" on the right so verified students can vote.',
                'Watch "Recent Activity" for an immutable log of administrative actions (never logs secret ballot choices).',
            ],
        },
        'bn': {
            'title': 'ড্যাশবোর্ড নির্দেশিকা — সিস্টেম যেভাবে কাজ করে',
            'summary': 'এই ড্যাশবোর্ডের প্রতিটি সংখ্যা সরাসরি ডাটাবেস থেকে আসে এবং প্রতি ৩০ সেকেন্ডে স্বয়ংক্রিয়ভাবে আপডেট হয়।',
            'points': [
                'নতুন নির্বাচন শুরু করতে উপরের "নতুন নির্বাচন" বাটনে ক্লিক করুন (শুরুতে Draft হিসেবে তৈরি হবে)।',
                'ডান পাশের "অপেক্ষমান যাচাইকরণ" থেকে ভোটারদের পরিচয় অনুমোদন করুন।',
                'নিচে "সাম্প্রতিক কার্যক্রম" অংশে প্রশাসনিক কাজের লগ দেখা যায় (ভোটের পছন্দ কখনোই লগ হয় না)।',
            ],
        },
    },
    'elections': {
        'en': {
            'title': 'Election Lifecycle Guide',
            'summary': 'Elections follow a safe 5-step path: Draft → Add Candidates → Open (with pre-flight check) → Close → Publish Results.',
            'points': [
                'New elections always start as Draft so you can configure candidates and eligibility safely.',
                'Supports Single Choice, Multiple Choice, and Ranked Choice (Instant-Runoff Voting).',
            ],
        },
        'bn': {
            'title': 'নির্বাচন পরিচালনা নির্দেশিকা',
            'summary': 'প্রতিটি নির্বাচন ৫টি নিরাপদ ধাপে চলে: খসড়া (Draft) → প্রার্থী যোগ → চালু (Open) → সমাপ্ত (Close) → ফলাফল প্রকাশ।',
            'points': [
                'নতুন নির্বাচন সবসময় Draft অবস্থায় তৈরি হয় যাতে ভুলবশত আগেভাগে ভোট শুরু না হয়।',
                'এখানে একক পছন্দ, একাধিক পছন্দ এবং র‍্যাংকড চয়েস (IRV) পদ্ধতি সমর্থিত।',
            ],
        },
    },
    'election_detail': {
        'en': {
            'title': 'Election Control Checklist',
            'summary': 'Follow the 5-step workflow bar above. Candidates lock automatically once voting begins.',
            'points': [
                'Use "Open Election" to run automatic readiness checks (candidates, eligible voters, valid schedule).',
                'After closing, use "Preview & Publish Results" to verify Participation == Anonymous Ballots before publishing.',
            ],
        },
        'bn': {
            'title': 'নির্বাচন নিয়ন্ত্রণ নির্দেশিকা',
            'summary': 'উপরের ৫-ধাপের চেকলিস্ট অনুসরণ করুন। ভোট শুরু হয়ে গেলে প্রার্থী পরিবর্তন লক হয়ে যায়।',
            'points': [
                '"Open Election" চাপলে সিস্টেম স্বয়ংক্রিয়ভাবে প্রার্থী, যোগ্য ভোটার ও সময়সূচি যাচাই করে।',
                'ভোট শেষে "Preview & Publish Results" দিয়ে ব্যালট মিলিয়ে তবেই ফলাফল প্রকাশ করা যায়।',
            ],
        },
    },
    'voters': {
        'en': {
            'title': 'Voter Verification & Access Control',
            'summary': 'Only Approved & Active voters can cast ballots in restricted elections.',
            'points': [
                'Use the quick "Approve" button for pending registrations or click "Review / Edit" to inspect protected ID documents.',
                'Verification documents are stored with random UUID names and blocked from public /media/ URLs.',
            ],
        },
        'bn': {
            'title': 'ভোটার যাচাইকরণ নির্দেশিকা',
            'summary': 'শুধুমাত্র অনুমোদিত (Approved) ও সক্রিয় ভোটাররাই সংরক্ষিত নির্বাচনে ভোট দিতে পারেন।',
            'points': [
                'অপেক্ষমান ভোটারদের সরাসরি "Approve" করুন অথবা "Review / Edit" থেকে পরিচয়পত্র দেখুন।',
                'ভোটারদের ডকুমেন্ট সুরক্ষিতভাবে সংরক্ষিত থাকে এবং পাবলিক URL থেকে কেউ দেখতে পারে না।',
            ],
        },
    },
    'candidates': {
        'en': {
            'title': 'Candidate Management Tip',
            'summary': 'Each candidate gets a unique symbol within an election (auto-generated like C-01 if left blank).',
            'points': [
                'Candidates can be edited or deleted before voting starts; once voting begins, they are locked for ballot integrity.',
            ],
        },
        'bn': {
            'title': 'প্রার্থী ব্যবস্থাপনা টিপস',
            'summary': 'প্রতিটি নির্বাচনের ভেতর প্রার্থীর প্রতীক ইউনিক হতে হবে (খালি রাখলে C-01 হিসেবে স্বয়ংক্রিয় তৈরি হবে)।',
            'points': [
                'ভোট শুরু হওয়ার আগে প্রার্থী সম্পাদনা বা মুছে ফেলা যায়; ভোট শুরু হলে তা লক হয়ে যায়।',
            ],
        },
    },
    'eligibility': {
        'en': {
            'title': 'Dynamic Eligibility Engine (Backend-Enforced)',
            'summary': 'Define who can vote using AND / OR rules across Institution, Department, Intake, Student ID, or a Manual Whitelist.',
            'points': [
                'The Live Evaluation panel on the right previews exactly who qualifies and explains why others are ineligible.',
                'Eligibility is re-checked on the server at the exact moment a ballot is cast.',
            ],
        },
        'bn': {
            'title': 'ডায়নামিক যোগ্যতা নীতিমালা (সার্ভার-নিয়ন্ত্রিত)',
            'summary': 'প্রতিষ্ঠান, বিভাগ, ইনটেক, স্টুডেন্ট আইডি অথবা ম্যানুয়াল তালিকা দিয়ে AND / OR শর্তে ভোটার নির্ধারণ করুন।',
            'points': [
                'ডান পাশের Live Evaluation তালিকা থেকে সাথে সাথেই দেখা যায় কে যোগ্য এবং কে কেন অযোগ্য।',
                'ভোট দেওয়ার ঠিক আগমুহূর্তে সার্ভার পুনরায় যোগ্যতা যাচাই করে।',
            ],
        },
    },
    'results': {
        'en': {
            'title': 'Results & Secret Ballot Integrity',
            'summary': 'Tallies are computed strictly from AnonymousVote records — zero voter identities are ever linked.',
            'points': [
                'Voters only see results after an Admin closes the election and publishes them (unless Live Aggregated is chosen).',
                'Export official CSV datasets, ReportLab PDFs, or printable reports.',
            ],
        },
        'bn': {
            'title': 'ফলাফল ও গোপন ব্যালট সুরক্ষা',
            'summary': 'ফলাফল শুধুমাত্র বেনামী ব্যালট (AnonymousVote) থেকে গণনা করা হয়—কোনো ভোটারের পরিচয় যুক্ত থাকে না।',
            'points': [
                'অ্যাডমিন আনুষ্ঠানিকভাবে প্রকাশ না করা পর্যন্ত সাধারণ ভোটার ফলাফল দেখতে পান না।',
                'এখান থেকে CSV, PDF রিপোর্ট এবং প্রিন্টযোগ্য সারসংক্ষেপ ডাউনলোড করা যায়।',
            ],
        },
    },
    'database': {
        'en': {
            'title': 'Database & Backup Safety',
            'summary': 'Create online SQLite backups (verified with PRAGMA integrity_check) stored outside public folders.',
            'points': [
                'Participation Records == Anonymous Ballots confirms 1-to-1 ballot reconciliation without revealing who voted for whom.',
                'Client computers over LAN never touch db.sqlite3 directly; all requests pass through Waitress WSGI.',
            ],
        },
        'bn': {
            'title': 'ডাটাবেস ও ব্যাকআপ নিরাপত্তা',
            'summary': 'এখান থেকে নিরাপদ SQLite ব্যাকআপ তৈরি ও ইন্টিগ্রিটি যাচাই করা যায়, যা পাবলিক ফোল্ডারের বাইরে সংরক্ষিত থাকে।',
            'points': [
                'Participation ও Anonymous Ballots সংখ্যা সমান থাকা প্রমাণ করে প্রতিটি ভোট সঠিকভাবে সংরক্ষিত হয়েছে।',
                'LAN ক্লায়েন্ট কম্পিউটারগুলো কখনোই সরাসরি ডাটাবেস ফাইল স্পর্শ করে না।',
            ],
        },
    },
    'audit': {
        'en': {
            'title': 'Activity & Security Audit Trail',
            'summary': 'Tracks logins, approvals, election changes, and backups while strictly filtering out passwords and ballot choices.',
            'points': [],
        },
        'bn': {
            'title': 'কার্যক্রম ও নিরাপত্তা অডিট লগ',
            'summary': 'লগইন, অনুমোদন, নির্বাচন পরিবর্তন ও ব্যাকআপের রেকর্ড এখানে সংরক্ষিত থাকে—পাসওয়ার্ড বা ভোটের পছন্দ কখনোই লগ হয় না।',
            'points': [],
        },
    },
    'voter_home': {
        'en': {
            'title': 'Voter Quick Guide',
            'summary': 'Elections you qualify for appear at the top with a live countdown timer.',
            'points': [
                'Click "Cast Vote" on any open eligible election, review your choice, and confirm.',
                'Your confirmation code proves you voted without ever linking your name to your chosen candidate.',
            ],
        },
        'bn': {
            'title': 'ভোটার নির্দেশিকা',
            'summary': 'আপনার জন্য প্রযোজ্য সক্রিয় নির্বাচনগুলো উপরে লাইভ কাউন্টডাউন টাইমারসহ দেখা যাচ্ছে।',
            'points': [
                'যেকোনো চলমান নির্বাচনে "ভোট দিন" ক্লিক করে প্রার্থী বাছাই করুন এবং নিশ্চিত করে জমা দিন।',
                'ভোট দেওয়ার পর প্রাপ্ত রশিদ কোড আপনার অংশগ্রহণ প্রমাণ করে, কিন্তু আপনার পছন্দ সম্পূর্ণ গোপন থাকে।',
            ],
        },
    },
    'vote_booth': {
        'en': {
            'title': 'Secret Ballot Protection',
            'summary': 'Your ballot is saved in two separate tables: one records that you voted, and another stores the anonymous vote.',
            'points': [],
        },
        'bn': {
            'title': 'গোপন ব্যালট সুরক্ষা',
            'summary': 'আপনার ভোট দুটি আলাদা টেবিলে সংরক্ষিত হয়: একটিতে কেবল অংশগ্রহণ রেকর্ড থাকে, অন্যটিতে নামহীন ব্যালট জমা হয়।',
            'points': [],
        },
    },
}
