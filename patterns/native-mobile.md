# Native mobile — guidance chưa có adapter

Áp dụng theo profile và feature scope, không ép mọi repo triển khai pattern này.

### NAT-001 — SHOULD — Ánh xạ theo platform

Giữ semantic roles; ánh xạ kích thước logical sang pt/dp theo platform và design, không khẳng định CSS px bằng kích thước vật lý. Dùng Dynamic Type/font scaling, VoiceOver/TalkBack, native safe area/keyboard, haptic chỉ bổ trợ.

**Verify:** Trên iOS/Android thật: font scaling, orientation, safe area, target size, AT; native adapter chưa được công bố ở RC này.

[Quay về Rulebook](../RULEBOOK.md)
