"""간단한 충돌 계산 도우미 (발 위치 원 vs 사각형/원)."""


def push_circle_out_of_box(x, y, radius, box):
    """원(x, y, radius)이 사각형 box(left, bottom, right, top)와 겹치면 밀어낼 (dx, dy)를 돌려준다.

    겹치지 않거나 사각형이 비어 있으면 (0, 0).
    """
    left, bottom, right, top = box
    if left == right:
        return 0.0, 0.0
    nearest_x = min(max(x, left), right)
    nearest_y = min(max(y, bottom), top)
    dx, dy = x - nearest_x, y - nearest_y
    distance = (dx * dx + dy * dy) ** 0.5
    if distance >= radius:
        return 0.0, 0.0
    if distance > 0:
        push = radius - distance
        return dx / distance * push, dy / distance * push
    # 원의 중심이 사각형 안: 가장 가까운 변 쪽으로 밀어냄
    exits = (
        (x - left + radius, -1, 0),
        (right - x + radius, 1, 0),
        (y - bottom + radius, 0, -1),
        (top - y + radius, 0, 1),
    )
    amount, sx, sy = min(exits)
    return sx * amount, sy * amount


def push_circle_out_of_circle(x, y, radius, other_x, other_y, other_radius):
    """원(x, y)이 다른 원과 겹치면 (x, y) 쪽을 밀어낼 (dx, dy)를 돌려준다."""
    dx, dy = x - other_x, y - other_y
    minimum = radius + other_radius
    distance = (dx * dx + dy * dy) ** 0.5
    if distance >= minimum:
        return 0.0, 0.0
    if distance == 0:
        dx, dy, distance = 0.0, -1.0, 1.0
    push = minimum - distance
    return dx / distance * push, dy / distance * push
