"""Các phép tính hình học và vật lý gần đúng cho 8 Ball Pool."""
from dataclasses import dataclass
import math
import numpy as np

TABLE_W = 2.0
TABLE_H = 1.0
BALL_R = 0.028
POCKETS = np.array([
    [0.0, 0.0], [1.0, 0.0], [2.0, 0.0],
    [0.0, 1.0], [1.0, 1.0], [2.0, 1.0]
], dtype=float)

@dataclass
class ShotResult:
    ghost: np.ndarray
    cut_angle_deg: float
    object_direction: np.ndarray
    cue_after: np.ndarray
    tangent_direction: np.ndarray
    notes: list

def unit(v):
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v)
    if n < 1e-10:
        raise ValueError("Hai điểm trùng nhau hoặc vectơ có độ dài bằng 0.")
    return v / n

def angle_deg(a, b):
    ua, ub = unit(a), unit(b)
    return math.degrees(math.acos(float(np.clip(np.dot(ua, ub), -1, 1))))

def ghost_ball(cue, obj, pocket, radius=BALL_R):
    """Tâm bi cái cần đi qua để bi mục tiêu đi theo hướng tới lỗ."""
    obj, pocket, cue = map(lambda x: np.asarray(x, dtype=float), (obj, pocket, cue))
    toward_pocket = unit(pocket - obj)
    ghost = obj - 2.0 * radius * toward_pocket
    cut = angle_deg(ghost - cue, toward_pocket)
    return ghost, cut

def reflect_point(point, wall):
    """Phản chiếu điểm qua một trong bốn thành băng: left/right/top/bottom."""
    x, y = map(float, point)
    if wall == "left": return np.array([-x, y])
    if wall == "right": return np.array([2*TABLE_W-x, y])
    if wall == "bottom": return np.array([x, -y])
    if wall == "top": return np.array([x, 2*TABLE_H-y])
    raise ValueError("Tên băng không hợp lệ.")

def bank_aim_point(start, target, wall):
    """Điểm ngắm hình học cho đường đi một băng, bỏ qua tổn hao và xoáy."""
    mirrored = reflect_point(target, wall)
    d = mirrored - np.asarray(start, dtype=float)
    if wall in ("left", "right"):
        if abs(d[0]) < 1e-10: return None
        t = (0 - start[0]) / d[0] if wall == "left" else (TABLE_W-start[0]) / d[0]
    else:
        if abs(d[1]) < 1e-10: return None
        t = (0 - start[1]) / d[1] if wall == "bottom" else (TABLE_H-start[1]) / d[1]
    hit = np.asarray(start, dtype=float) + t*d
    if not (0 <= t <= 1): return None
    if wall in ("left", "right") and not (0 <= hit[1] <= TABLE_H): return None
    if wall in ("top", "bottom") and not (0 <= hit[0] <= TABLE_W): return None
    return hit

def cushion_bounce(direction, wall, restitution=0.92):
    d = unit(direction).copy()
    if wall in ("left", "right"): d[0] *= -restitution
    else: d[1] *= -restitution
    return unit(d)

def ray_circle_collision(origin, direction, center, radius=2*BALL_R):
    """Khoảng cách tới lần đầu tia chạm vùng va chạm của bi mục tiêu."""
    o = np.asarray(origin, float); d = unit(direction); c = np.asarray(center, float)
    oc = o-c
    b = 2*np.dot(oc,d); cc = np.dot(oc,oc)-radius**2
    disc = b*b-4*cc
    if disc < 0: return None
    roots = [(-b-math.sqrt(disc))/2, (-b+math.sqrt(disc))/2]
    valid = [t for t in roots if t >= 0]
    return min(valid) if valid else None

def simulate_cue_path(start, direction, power=0.7, spin_x=0.0, spin_y=0.0,
                      max_bounces=4, steps=500):
    """
    Mô hình minh họa: spin_x tạo lệch ngang nhỏ, spin_y thay đổi độ dài/độ bật.
    Đây không phải công thức nội bộ đã được xác nhận của Miniclip.
    """
    p = np.array(start, dtype=float)
    d = unit(direction)
    power = float(np.clip(power, 0.05, 1.0))
    # Hiệu ứng xoáy chỉ là hệ số giả lập để người dùng thử nghiệm.
    d = unit(d + np.array([spin_x, spin_y*0.12]))
    distance = 0.15 + power*2.3
    points = [p.copy()]
    bounces = 0
    remaining = distance
    for _ in range(steps):
        if remaining <= 1e-4: break
        candidates = []
        if d[0] > 1e-9: candidates.append(((TABLE_W-BALL_R-p[0])/d[0], "right"))
        if d[0] < -1e-9: candidates.append(((BALL_R-p[0])/d[0], "left"))
        if d[1] > 1e-9: candidates.append(((TABLE_H-BALL_R-p[1])/d[1], "top"))
        if d[1] < -1e-9: candidates.append(((BALL_R-p[1])/d[1], "bottom"))
        candidates = [(t,w) for t,w in candidates if t >= 0]
        if not candidates: break
        t, wall = min(candidates, key=lambda z:z[0])
        if t >= remaining:
            p = p + d*remaining
            points.append(p.copy())
            break
        p = p + d*t
        points.append(p.copy())
        remaining -= t
        if bounces >= max_bounces: break
        d = cushion_bounce(d, wall, restitution=0.88 + 0.08*power)
        # xoáy ngang làm thay đổi nhẹ hướng sau băng trong mô hình minh họa
        d = unit(d + np.array([spin_x*0.035, spin_y*0.035]))
        bounces += 1
        p += d*1e-5
    return np.array(points)

def analyze_shot(cue, obj, pocket, radius=BALL_R):
    cue, obj, pocket = [np.asarray(v, float) for v in (cue,obj,pocket)]
    ghost, cut = ghost_ball(cue,obj,pocket,radius)
    incoming = unit(ghost-cue)
    obj_dir = unit(pocket-obj)
    # Va chạm hai bi cùng khối lượng, bi cái đi theo tiếp tuyến trong mô hình lý tưởng.
    tangent = np.array([-obj_dir[1], obj_dir[0]])
    cue_after = incoming - np.dot(incoming,obj_dir)*obj_dir
    if np.linalg.norm(cue_after) < 1e-8: cue_after = tangent
    else: cue_after = unit(cue_after)
    notes = []
    if cut < 15: notes.append("Cú đánh dày: dễ kiểm soát hướng bi cái.")
    elif cut < 45: notes.append("Góc cắt trung bình: cần căn điểm tiếp xúc cẩn thận.")
    else: notes.append("Cú mỏng: sai số ngắm nhỏ có thể làm trượt bi.")
    if cut > 75: notes.append("Góc cắt rất mỏng; cân nhắc đường băng hoặc cú an toàn.")
    return ShotResult(ghost, cut, obj_dir, cue_after, tangent, notes)


def simulate_shot(cue, object_balls, angle_deg_value, power=0.7,
                  spin_x=0.0, spin_y=0.0, duration=5.0, dt=0.004):
    """
    Mô phỏng gần đúng nhiều bi: va chạm đàn hồi, ma sát giảm tốc,
    phản xạ băng và hiệu ứng xoáy đơn giản.
    Tọa độ chuẩn hóa của bàn 2 x 1.
    """
    cue = np.asarray(cue, dtype=float)
    balls = [cue.copy()] + [np.asarray(p, dtype=float).copy() for p in object_balls]
    n = len(balls)
    theta = math.radians(angle_deg_value)
    velocities = [np.array([math.cos(theta), math.sin(theta)]) * (0.35 + 2.4*power)]
    velocities += [np.zeros(2) for _ in object_balls]
    paths = [[p.copy()] for p in balls]
    # Xoáy ngang tạo độ cong nhỏ; xoáy dọc ảnh hưởng độ giảm tốc.
    side = float(np.clip(spin_x, -1, 1))
    follow = float(np.clip(spin_y, -1, 1))
    radius = BALL_R
    restitution = 0.94
    steps = int(duration/dt)
    for step in range(steps):
        moving = False
        for i in range(n):
            v = velocities[i]
            speed = np.linalg.norm(v)
            if speed > 0.003:
                moving = True
                # Hiệu ứng cong rất nhẹ do xoáy ngang, chỉ để mô hình hóa định tính.
                if i == 0 and abs(side) > 1e-4:
                    perp = np.array([-v[1], v[0]]) / max(speed, 1e-9)
                    v += perp * side * 0.018 * dt * speed
                # ma sát lăn gần đúng; xoáy tiến/lùi điều chỉnh nhẹ giảm tốc
                decel = 0.20 * (1.0 - 0.12*follow) 
                v *= max(0.0, 1.0 - decel*dt/max(speed, 0.05))
                balls[i] += v*dt
            # Băng
            if balls[i][0] < radius:
                balls[i][0] = radius
                velocities[i][0] = abs(velocities[i][0])*restitution
            elif balls[i][0] > TABLE_W-radius:
                balls[i][0] = TABLE_W-radius
                velocities[i][0] = -abs(velocities[i][0])*restitution
            if balls[i][1] < radius:
                balls[i][1] = radius
                velocities[i][1] = abs(velocities[i][1])*restitution
            elif balls[i][1] > TABLE_H-radius:
                balls[i][1] = TABLE_H-radius
                velocities[i][1] = -abs(velocities[i][1])*restitution
        # Va chạm từng cặp bi, coi cùng khối lượng
        for i in range(n):
            for j in range(i+1,n):
                delta = balls[j]-balls[i]
                dist = np.linalg.norm(delta)
                min_dist = 2*radius
                if dist < min_dist and dist > 1e-10:
                    normal = delta/dist
                    overlap = min_dist-dist
                    balls[i] -= normal*(overlap/2)
                    balls[j] += normal*(overlap/2)
                    rel = np.dot(velocities[i]-velocities[j], normal)
                    if rel > 0:
                        impulse = (1+restitution)*rel/2
                        velocities[i] -= impulse*normal
                        velocities[j] += impulse*normal
        for i in range(n):
            if step % 4 == 0:
                paths[i].append(balls[i].copy())
        if not moving:
            break
    return [np.array(p) for p in paths]
