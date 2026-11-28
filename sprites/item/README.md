# 아이템 스프라이트

- item_heal.png : 회복 물약 (힐팩)
- item_bomb.png : 폭탄

한 장 24 x 24, 애니메이션 없음. 게임에서는 3배(72 x 72)로 그림. 바닥 그림자 포함, 그림 아래쪽(y=22)이 바닥.

```python
self.image.draw(self.x, self.y, 72, 72)
```

## 게임에 넣을 때 나눈 그림 (원본에서 자동으로 만듦)
- item_heal_body.png / item_bomb_body.png : 그림자를 뺀 몸통 (떨어지는 동안 몸통만 위에 그림)
- item_shadow.png : 바닥 그림자 (두 그림의 그림자를 합친 타원, 몸통에 가려졌던 가운데까지 채움)
- 코드: `source/item.py`의 `FieldItem`, 떨어뜨리기는 `ingame_mode.py`의 `_update_items`
