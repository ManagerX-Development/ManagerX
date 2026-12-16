from pydantic import BaseModel
from typing import Optional, List, Dict, Any, Union

# =============================================================================
# Auth Models
# =============================================================================
class EmailLoginRequest(BaseModel):
    email: str
    password: str

class CallbackRequest(BaseModel):
    code: str

# =============================================================================
# Settings Models
# =============================================================================
class GeneralSettingsUpdate(BaseModel):
    language: Optional[str] = None
    user_role_id: Optional[Union[str, int]] = None
    team_role_id: Optional[Union[str, int]] = None

class WelcomeSettingsUpdate(BaseModel):
    channel_id: Optional[Union[str, int]] = None
    auto_role_id: Optional[Union[str, int]] = None
    enabled: Optional[bool] = None
    welcome_message: Optional[str] = None
    embed_enabled: Optional[bool] = None
    embed_color: Optional[str] = None
    embed_title: Optional[str] = None
    embed_description: Optional[str] = None
    embed_footer: Optional[str] = None
    ping_user: Optional[bool] = None

class AntiSpamSettingsUpdate(BaseModel):
    log_channel_id: Optional[Union[str, int]] = None
    max_messages: Optional[int] = 5
    time_frame: Optional[int] = 10
    duplicate_limit: Optional[int] = 3
    mention_limit: Optional[int] = 5
    timeout_seconds: Optional[int] = 300
    delete_messages: bool = True

class GlobalChatSettingsUpdate(BaseModel):
    channel_id: Optional[Union[str, int]] = None
    embed_color: Optional[str] = None

class LoggingSettingsUpdate(BaseModel):
    channel_id: Optional[Union[str, int]] = None
    enabled: bool = True
    log_messages: bool = True
    log_members: bool = True
    log_mod: bool = True
    log_server: bool = True
    log_voice: bool = True

class AutoRoleSettingsUpdate(BaseModel):
    role_id: Optional[Union[str, int]] = None
    enabled: Optional[bool] = None

class AutoDeleteItem(BaseModel):
    channel_id: Union[str, int]
    duration: int
    exclude_pinned: Optional[bool] = True
    exclude_bots: Optional[bool] = False

class NewsSyncUpdate(BaseModel):
    channel_id: Union[str, int]
    network_id: Optional[str] = None
    is_master: bool = False
    official: bool = False

class TempVCSettingsUpdate(BaseModel):
    creator_channel_id: Optional[Union[str, int]] = None
    category_id: Optional[Union[str, int]] = None
    auto_delete_time: Optional[int] = 0
    ui_enabled: Optional[bool] = False
    ui_prefix: Optional[str] = "🔧"

# =============================================================================
# Admin Models
# =============================================================================
class BlacklistAddRequest(BaseModel):
    user_id: str
    reason: Optional[str] = "Kein Grund angegeben"

# =============================================================================
# Management Models
# =============================================================================
class AutoResponderAddRequest(BaseModel):
    keyword: str
    response: str
    match_type: Optional[str] = "partial"

class ApplicationQuestionsUpdate(BaseModel):
    questions: List[str]

class BackupCreateRequest(BaseModel):
    name: str

class BackupRestoreRequest(BaseModel):
    confirm_guild_replacement: bool = False

# =============================================================================
# User Models
# =============================================================================
class UserSettingsUpdate(BaseModel):
    language: Optional[str] = None
    is_private: Optional[bool] = None
