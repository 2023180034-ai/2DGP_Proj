# 회복 이펙트 (초록 +)

| 파일 | 넣을 곳 |
|---|---|
| heal_plus.png (9 x 9) | `resource/image/heal_plus.png` |
| heal_effect.py | `objects/heal_effect.py` |

## 동작
- 물약을 먹으면 캐릭터 **왼쪽 옆 · 오른쪽 옆 · 머리 위**에 + 3개가 0.12초 간격으로 톡 튀어나옴 (얼굴은 가리지 않음)
- 각각 0.8초 동안 48px 떠오르고, 마지막 40% 동안 투명해지며 사라짐
- 캐릭터가 움직이면 같이 따라감. 다 끝나면 스스로 `game_world`에서 빠짐

## 연결 (회복 아이템 먹을 때)
```python
from objects.heal_effect import HealEffect

# item.py — 회복 아이템과 플레이어가 부딪혔을 때
def handle_collision(self, group, other):
    if group == 'player:item' and self.kind == 'heal':
        other.hp = min(other.max_hp, other.hp + HEAL_AMOUNT)
        game_world.add_object(HealEffect(other), 6)     # 6 = EFFECT 레이어
        game_world.remove_object(self)
```

## 조절
`heal_effect.py` 맨 위 상수만 바꾸면 됩니다: 개수 `COUNT`, 간격 `GAP`, 시간 `LIFE`, 높이 `RISE`, 크기 `PLUS_SIZE`.
