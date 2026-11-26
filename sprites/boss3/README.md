# 보스 3 드래곤 — 스킬 4·5 스프라이트

규칙은 `dragon_sprites.zip`(idle / walk), `dragon_skill_sprites.zip`(스킬 1~3)과 같습니다.

- **phase1/** : 1페이즈, **phase2/** : 2페이즈 (`_p2`, 칸 배치·프레임 수 동일 → 이미지만 교체)
- **effect/** : 이펙트 (두 페이즈 공용)
- **preview/** : 확인용 GIF

---

## 스킬 4. 공중 브레스 (격자)

### 드래곤 동작 — 새 그림 없음, 스킬 3 동작 재사용
| 단계 | 쓰는 시트 (`dragon_skill_sprites.zip`) | 코드 |
|---|---|---|
| 이륙 | `dragon_jump` → `dragon_hover` | height를 계속 올려 화면 위로 내보냄. 화면 밖으로 나가면 그리지 않고 피격 판정도 끔 |
| 1차·2차 | (그리지 않음) | 드래곤은 화면 밖. 그림자도 안 그림 |
| 착지 | `dragon_dive` | 화면 위에서 height를 줄이며 내려옴. 4 프레임에 `landing_burst` |

### 이펙트
격자는 **띠 굵기 120px, 네모 칸 240px** (문서 값). 그림은 1/3 크기로 그려져 있어 **3배**로 그리면 딱 맞습니다.

| 파일 | 한 칸 | 프레임 | 3배 크기 | 쓰는 곳 |
|---|---|---|---|---|
| grid_line_h_warning.png | 80 x 40 | 8 | 240 x 120 | 1차 예고 — 가로 띠 |
| grid_line_v_warning.png | 40 x 80 | 8 | 120 x 240 | 1차 예고 — 세로 띠 |
| grid_line_h_flame.png | 80 x 40 | 12 | 240 x 120 | 1차 브레스 — 가로 띠 |
| grid_line_v_flame.png | 40 x 80 | 12 | 120 x 240 | 1차 브레스 — 세로 띠 |
| grid_cell_warning.png | 80 x 80 | 8 | 240 x 240 | 2차 예고 — 네모 칸 |
| grid_cell_flame.png | 80 x 80 | 12 | 240 x 240 | 2차 브레스 — 네모 칸 |

- 예고 8프레임: 점점 진해짐 (예고 1.5초 동안 한 번 재생 후 마지막 프레임 유지)
- 불길 12프레임: **0~2 붙음 / 3~8 반복 / 9~11 꺼짐** (브레스 1초 동안 3~8 반복)
- 띠·칸 모두 **이어 붙일 수 있게(타일)** 그려져 있어서, 길게 늘어놓으면 이음매가 자연스럽습니다. 띠가 교차하는 120x120 자리는 가로 띠 타일의 왼쪽 절반(40x40)으로 채우면 됩니다.

```python
BAND, CELL = 120, 240
PERIOD = BAND + CELL           # 360
# 1차: 격자 줄
for gx in range(nx):
    for gy in range(ny):
        x0, y0 = left + gx * PERIOD, bottom + gy * PERIOD
        # 가로 띠 (교차점 오른쪽 240)
        img_h.clip_draw(f * 80, 0, 80, 40, x0 + BAND + CELL / 2, y0 + BAND / 2, 240, 120)
        # 세로 띠 (교차점 위쪽 240)
        img_v.clip_draw(f * 40, 0, 40, 80, x0 + BAND / 2, y0 + BAND + CELL / 2, 120, 240)
        # 교차점
        img_h.clip_draw(f * 80, 0, 40, 40, x0 + BAND / 2, y0 + BAND / 2, 120, 120)
# 2차: 네모 칸
        img_c.clip_draw(f * 80, 0, 80, 80, x0 + BAND + CELL / 2, y0 + BAND + CELL / 2, 240, 240)
```

판정: 1차는 "플레이어가 네모 칸 안에 **없으면** 피격", 2차는 "네모 칸 안에 **있으면** 피격"으로 하면 그림과 딱 맞습니다.

```python
lx = (px - left) % PERIOD; ly = (py - bottom) % PERIOD
in_cell = lx >= BAND and ly >= BAND
```

---

## 스킬 5. 앞발 공격

### 드래곤 동작 `dragon_slam` (9프레임, 칸 256 x 200, 줄 순서는 idle/walk와 같음)
| 프레임 | 내용 |
|---|---|
| 0~3 | 앞발을 치켜들고 고개를 듦 (예고 0.6초) |
| 4 | 정점에서 멈칫 |
| **5** | **내려침 — 피해 판정 + `paw_impact` 생성** |
| 6~8 | 앞발 내리고 원래 자세 (빈틈 0.8초) |

### 이펙트
| 파일 | 한 칸 | 프레임 | 설명 |
|---|---|---|---|
| paw_warning.png | 208 x 208 | 8 | 120° 부채꼴 예고, **오른쪽을 향함**. 안쪽에서 차오르며 진해짐 |
| paw_impact.png | 208 x 208 | 10 | 부채꼴 충격파 + 금 + 튀는 돌 + 먼지 |

- 두 이미지 모두 **칸 가운데(104, 104)가 부채꼴 꼭짓점**(앞발 위치)입니다. 3배로 그리면 반지름 300px (문서 값).
- 방향은 `clip_composite_draw`로 회전: 오른쪽 0, 위 π/2, 왼쪽 π, 아래 -π/2
- 부채꼴은 위아래로 0.62배 눌려 있습니다 (탑뷰 원근). 판정도 같은 비율로 하면 그림과 일치합니다.

```python
ang = {'right': 0, 'up': math.pi / 2, 'left': math.pi, 'down': -math.pi / 2}[self.dir]
self.paw_warn.clip_composite_draw(f * 208, 0, 208, 208, ang, '', paw_x, paw_y, 624, 624)
```

---

## 걷기 스프라이트
`dragon_sprites.zip`에 이미 있습니다: `phase1/dragon_walk.png`, `phase2/dragon_walk_p2.png` (8프레임, 4방향).
