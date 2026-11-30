# 보스 2 맵 + 기둥

## 파일

```
sprites/map/
  boss2_map.png          맵 (5760x4680, 도트 원본 1920x1560을 3배)
  pillar.png             기둥 96x128 칸 3개: 멀쩡함 / 금 감 / 크게 금 감
  pillar_break.png       부서지는 애니메이션 96x128 칸 10개
  pillar_broken.png      부서진 뒤 남는 밑동 + 돌무더기 96x128
  pillar_summon.png      소환 애니메이션 96x128 칸 14개
source/
  pillar.py              Pillar 클래스, PILLAR_POSITIONS
boss2_map_native.png     맵 도트 원본 (수정용)
boss2_map_pillars_preview.png   기둥을 놓은 모습 + 보스가 기둥 위에 선 모습 (원본 크기)
```

기둥은 **맵 그림에 넣지 않고 따로 그린다.** 부서지거나 보스가 위에 올라서야 해서 객체로 두는 게 편하다.

## 맵 좌표 (pico2d 아래 기준, 게임 크기 px)

| 구분 | 범위 (left, bottom, right, top) |
|---|---|
| 걸을 수 있는 바닥 | x 168 ~ 5592, y 156 ~ 4152 |
| 위 성벽 충돌 | (0, 4152, 5760, 4680) |
| 왼쪽 성벽 충돌 | (0, 0, 168, 4680) |
| 오른쪽 성벽 충돌 | (5592, 0, 5760, 4680) |
| 아래 성벽 충돌 | (0, 0, 5760, 156) |
| 가운데 원 중심 | (2880, 2154), 반지름 690 |
| 들어오는 문 / 본성 문 | 둘 다 x = 2880 |

## 기둥

- 위치 12개: `PILLAR_POSITIONS` (가운데 원을 둘러싼 8개 + 네 귀퉁이 4개). 값은 기둥 **바닥 가운데**.
- 충돌 상자: 받침 크기 120x54 (받침 앞면 + 윗면). 부서지면 충돌이 없어져서 지나갈 수 있다.
- 내구: `hit()`을 부를 때마다 금이 커지고, `HP`(5)번째에 부서진다 (공격 5번, 폭탄은 한 방).
- 보스가 올라서기: `top()` = 기둥 머리 윗면 (바닥에서 234px 위). 보스를 그 좌표에 그리고, **기둥보다 나중에** 그린다.
- 소환: `Pillar(x, y, summon=True)`로 만들면 땅에서 솟아오르며 등장한다.
  - 0~3프레임: 기둥이 나올 자리의 땅이 붉게 갈라짐 (예고)
  - 4~9프레임: 기둥이 흔들리며 솟아오름, 흙·돌 조각이 튐
  - 10~13프레임: 먼지가 가라앉음 -> 끝나면 보통 기둥(`alive`)이 됨
  - 8프레임부터 충돌이 생김. 그 자리에 플레이어가 서 있으면 밀어내거나 피해를 주는 처리는 따로 정하면 된다.
- 기둥이 부서질 때 보스가 위에 있으면 떨어뜨리거나 바로 텔레포트시키는 처리는 보스 코드에서 정하면 된다 (`alive`가 False가 됨).

```python
from pillar import Pillar, PILLAR_POSITIONS

def init():
    global pillars
    Pillar.to_screen = camera.to_screen            # 카메라 쓰는 경우
    pillars = [Pillar(x, y) for x, y in PILLAR_POSITIONS]
    for p in pillars:
        game_world.add_object(p, 1)                # 바닥보다 위, 캐릭터와 같은 층

# 폭탄이 터졌을 때
for p in pillars:
    if p.alive and abs(p.x - bomb.x) < 150 and abs(p.y - bomb.y) < 150:
        p.hit()

# 보스 텔레포트
targets = [p for p in pillars if p.alive]
if targets:
    p = random.choice(targets)
    boss.x, boss.y = p.top()
    boss.on_pillar = p
```

캐릭터와 기둥이 겹칠 때 앞뒤 순서는 y값으로 정렬해서 그리면 자연스럽다 (y가 큰 쪽을 먼저).
