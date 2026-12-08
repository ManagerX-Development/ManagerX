# Copyright (c) 2025 OPPRO.NET Network

class GlobalChatConfig:
    RATE_LIMIT_MESSAGES = 15
    RATE_LIMIT_SECONDS = 60
    CACHE_DURATION = 180
    CLEANUP_DAYS = 30
    MIN_MESSAGE_LENGTH = 0
    DEFAULT_MAX_MESSAGE_LENGTH = 1900
    DEFAULT_EMBED_COLOR = '#5865F2'
    MAX_FILE_SIZE_MB = 25
    MAX_ATTACHMENTS = 10
    ALLOWED_IMAGE_FORMATS = ['png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp']
    ALLOWED_VIDEO_FORMATS = ['mp4', 'mov', 'webm', 'avi', 'mkv']
    ALLOWED_AUDIO_FORMATS = ['mp3', 'wav', 'ogg', 'm4a', 'flac']
    ALLOWED_DOCUMENT_FORMATS = ['pdf', 'txt', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'zip', 'rar', '7z']
    BOT_OWNERS = [1093555256689959005, 1427994077332373554]
    DISCORD_INVITE_PATTERN = (
        r'(?i)\bdiscord(?:app)?\s*(?:\.|\[\s*(?:dot|\.)\s*\]|\(\s*dot\s*\)|\s+dot\s*)'
        r'\s*(?:gg|com\s*/\s*invite|gift)\s*/\s*[a-zA-Z0-9-]+\b'
    )
    BLOCKED_KEYWORDS = [
        'nsfw', 'porn', 'porno', 'pornografie', 'pornography', 'pornographic',
        'pornografisch', 'xxx', 'nude', 'nudes', 'naked', 'nackt', 'nacktfoto',
        'nacktfotos', 'nacktbild', 'nacktbilder', 'nude pic', 'nude pics',
        'send nudes', 'dickpic', 'dick pics', 'penisbild', 'penisbilder',
        'sexvideo', 'sexvideos', 'hentai', 'erotik', 'erotic', 'sex',
        'sexual', 'sexuell', 'sexuelle', 'sexchat', 'sexting', 'onlyfans',
        'milf', 'dildo', 'vibrator', 'orgie', 'dick', 'penis',
        'schwanz', 'pussy', 'fotze', 'vagina', 'vulva', 'klitoris', 'clit',
        'cock', 'tits', 'titten', 'boobs', 'brustwarze', 'blowjob', 'blow job',
        'handjob', 'hand job', 'masturbation', 'masturbieren', 'wichsen',
        'wichser', 'jerk off', 'jerking off', 'orgasm', 'orgasmus', 'cum',
        'sperm', 'ejakulat', 'anal',
        'gangbang', 'bdsm', 'fetish', 'fetisch', 'slut', 'schlampe',
        'fuck', 'fucking', 'shit', 'bullshit', 'bitch', 'ass', 'asshole',
        'arschloch', 'nutte', 'nutten', 'scheisse', 'scheiße', 'kacke',
        'fick', 'ficken', 'gefickt', 'verfickt', 'hurensohn', 'missgeburt',
        'vollidiot'
    ]
