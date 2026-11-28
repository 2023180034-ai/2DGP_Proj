# 폭탄 폭발 이펙트

| 파일 | 넣을 곳 |
|---|---|
| bomb_explosion.png (96 x 96, 12프레임 가로) | `resource/image/bomb_explosion.png` |
| bomb_explosion.py | `objects/bomb_explosion.py` |

## 프레임
| 프레임 | 내용 |
|---|---|
| 0 | 하얀 번쩍임 |
| 1~4 | 불덩이가 커지며 충격파 고리 · 쇳조각이 튐 (**피해 판정은 1프레임 = 터지는 순간 한 번**) |
| 5~8 | 불이 붉게 식으며 검은 연기로 바뀜 |
| 9~11 | 연기가 흩어지고 그을린 자국이 옅어지며 사라짐 |

게임에서 3배(288 x 288)로 그립니다. 한 프레임 0.07초, 전체 약 0.84초. 다 끝나면 스스로 `game_world`에서 빠집니다.

## 연결 (폭탄이 터질 때)
```python
from objects.bomb_explosion import BombExplosion

# 폭탄이 땅에 떨어져 터지는 순간
game_world.add_object(BombExplosion(self.x, self.y), 6)    # 6 = EFFECT 레이어
# 피해 판정('bomb:boss')은 지금처럼 폭탄 쪽에서 한 번만
game_world.remove_object(self)
```

크기는 `SCALE`, 속도는 `FRAME_TIME`만 바꾸면 됩니다. 폭발 판정 범위를 그림과 맞추려면 반지름 약 100px(3배 기준)입니다.
