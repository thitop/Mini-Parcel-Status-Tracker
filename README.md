# Mini Parcel & Status Tracker

เว็บแอปสำหรับบันทึกพัสดุและติดตามสถานะการจัดส่ง สร้างพัสดุ ดูรายการแบบแบ่งหน้าและกรองตามสถานะ และเปลี่ยนสถานะตามกฎที่กำหนด

| ส่วน | เทคโนโลยี |
|---|---|
| Frontend | Vue 3 + TypeScript + Vite + Vuetify 4, serve ด้วย nginx |
| Backend | Python 3.14, FastAPI, SQLAlchemy 2 (async) + asyncpg, redis-py |
| ฐานข้อมูล / Cache | PostgreSQL 16, Redis 7 |
| ทดสอบ | pytest + pytest-asyncio + fakeredis (backend), Node test runner (frontend) |
| รันระบบ | Docker Compose |

## สถาปัตยกรรม

```
Browser ──▶ frontend (nginx :8080)
              ├── /        ไฟล์ SPA ที่ build แล้ว
              └── /api/*  ──▶ backend (FastAPI :8000)
                                ├── router   (HTTP, validation, error format)
                                ├── service  (business logic, กฎสถานะ, cache)
                                ├── repository ──▶ PostgreSQL
                                └── cache      ──▶ Redis
```

nginx ส่งต่อ `/api` ไปที่ backend หน้าเว็บกับ API จึงอยู่ origin เดียวกัน ไม่ต้องตั้ง CORS และไม่ต้องฝัง URL ของ API ตอน build

## วิธีรัน

ต้องมี Docker Desktop (หรือ Docker Engine + Compose v2)

```bash
docker compose up --build
```

| ที่อยู่ | ใช้ทำอะไร |
|---|---|
| http://localhost:8080 | หน้าเว็บ |
| http://localhost:8000/docs | Swagger (เอกสาร API) |

ไม่ต้องมีไฟล์ `.env` ก็รันได้ เพราะทุกค่าใน `docker-compose.yml` มีค่า default ถ้าต้องการเปลี่ยนค่า ให้คัดลอก `.env.example` เป็น `.env` แล้วแก้

```bash
cp .env.example .env
```

ปิดระบบด้วย `docker compose down` (ข้อมูลยังอยู่) หรือ `docker compose down -v` (ลบข้อมูลใน database ทิ้งด้วย)

## วิธีรัน Unit Test

**Backend ผ่าน Docker** (ไม่ต้องติดตั้ง Python ในเครื่อง):

```bash
docker compose run --rm --no-deps backend pytest -v
```

test ไม่ต่อ PostgreSQL หรือ Redis จริง ใช้ fake repository และ fakeredis แทน `--no-deps` จึงสั่งไม่ให้เปิด service อื่นขึ้นมาด้วย

**Backend แบบ local** (Python 3.14):

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -v
```

**Frontend** (Node 26 ใช้ test runner ที่มากับ Node):

```bash
cd frontend
npm install
npm test
```

| ไฟล์ test | ครอบคลุม |
|---|---|
| `backend/tests/test_status_rules.py` | ทุกคู่ของการเปลี่ยนสถานะ: ห้ามข้ามขั้น ห้ามย้อนกลับ ยกเลิกได้จาก PENDING/PACKED เท่านั้น สถานะสุดท้าย |
| `backend/tests/test_schemas.py` | ค่าว่าง ช่องว่างล้วน ความยาวเกิน ส่ง status/tracking_number มาตอนสร้างแล้วถูกละเลย |
| `backend/tests/test_tracking.py` | รูปแบบเลขพัสดุ และเลขที่สุ่มไม่ซ้ำกัน |
| `backend/tests/test_cache.py` | อ่าน/เขียน/ลบ cache และ Redis ล่มแล้วไม่ทำให้ request พัง |
| `backend/tests/test_services.py` | สร้างพัสดุ, เลขซ้ำแล้วสุ่มใหม่, cache hit/miss, ลบ cache หลังเปลี่ยนสถานะ, request ชนกัน |
| `backend/tests/test_api.py` | endpoint, HTTP status code และรูปแบบ error |
| `frontend/src/api/client.test.ts` | การแปลง error จาก API และกรณีเชื่อมต่อไม่ได้ |

## API

| Method | Path | คำอธิบาย | สำเร็จ | Error |
|---|---|---|---|---|
| `POST` | `/parcels` | สร้างพัสดุ (สถานะเริ่มต้น `PENDING` เสมอ, ระบบสร้างเลขพัสดุให้) | 201 | 422 |
| `GET` | `/parcels?page=1&page_size=10&status=PENDING` | รายการพัสดุ ใหม่สุดก่อน, `page_size` 1–100, `status` ไม่บังคับ | 200 | 422 |
| `GET` | `/parcels/{id}` | รายละเอียดพัสดุ (ผ่าน Redis cache, header `X-Cache: HIT/MISS`) | 200 | 404, 422 |
| `PATCH` | `/parcels/{id}/status` | เปลี่ยนสถานะ body `{"status": "PACKED"}` | 200 | 404, 409, 422 |

ตัวอย่าง body ตอนสร้าง:

```json
{ "sender_name": "ร้านตัวอย่าง", "receiver_name": "สมชาย ใจดี", "destination": "88/12 ถ.นิมมานเหมินท์ เชียงใหม่ 50200" }
```

พัสดุที่ตอบกลับมี `allowed_next_statuses` บอกว่าเปลี่ยนไปสถานะไหนได้บ้าง หน้าเว็บใช้ค่านี้แสดงปุ่ม กฎทั้งหมดจึงอยู่ที่ backend ที่เดียว

รายการตอบกลับเป็น `{"items": [...], "total": 12, "page": 1, "page_size": 10, "total_pages": 2}`

### รูปแบบ Error

ทุก endpoint ตอบ error รูปแบบเดียวกัน รวมถึง error ที่ไม่คาดคิด (เช่น DB ล่ม) ซึ่งตอบ `500` code `INTERNAL_ERROR`:

```json
{ "error": { "code": "INVALID_STATUS_TRANSITION", "message": "Cannot change status from PENDING to SHIPPED. Allowed next: PACKED, CANCELLED" } }
```

```json
{ "error": { "code": "VALIDATION_ERROR", "message": "Invalid request data",
             "details": [ { "field": "body.sender_name", "message": "String should have at least 1 character" } ] } }
```

| HTTP | code | เมื่อไร |
|---|---|---|
| 422 | `VALIDATION_ERROR` | ข้อมูลว่าง/ยาวเกิน, status ไม่มีในระบบ, page (1–1,000,000) หรือ id ไม่ถูกต้อง |
| 404 | `PARCEL_NOT_FOUND` | ไม่มีพัสดุ id นี้ |
| 409 | `INVALID_STATUS_TRANSITION` | เปลี่ยนสถานะผิดกฎ, เปลี่ยนเป็นสถานะเดิม, อยู่ในสถานะสุดท้ายแล้ว หรือมีคนเปลี่ยนสถานะไปก่อน |
| 500 | `TRACKING_NUMBER_GENERATION_FAILED` | สุ่มเลขพัสดุชนกับของเดิม 3 ครั้งติด (แทบเป็นไปไม่ได้) |
| 500 | `INTERNAL_ERROR` | error ที่ไม่คาดคิด เช่น เชื่อมต่อ DB ไม่ได้ (รายละเอียดอยู่ใน log ของ backend) |

## กฎการเปลี่ยนสถานะ

```
PENDING ──▶ PACKED ──▶ SHIPPED ──▶ DELIVERED
   │           │
   └───────────┴──▶ CANCELLED
```

| สถานะปัจจุบัน | เปลี่ยนเป็นได้ |
|---|---|
| `PENDING` | `PACKED`, `CANCELLED` |
| `PACKED` | `SHIPPED`, `CANCELLED` |
| `SHIPPED` | `DELIVERED` |
| `DELIVERED` | ไม่ได้ (สถานะสุดท้าย) |
| `CANCELLED` | ไม่ได้ (สถานะสุดท้าย) |

กฎทั้งหมดอยู่ในตาราง `ALLOWED_TRANSITIONS` ใน `backend/app/status_rules.py` ถ้าต้องการเปลี่ยนกฎ แก้ที่ตารางนี้ที่เดียว API, ข้อความ error, ปุ่มบนหน้าเว็บ และทางแยก CANCELLED ในแผนภาพจะเปลี่ยนตาม (ลำดับสถานีของเส้นหลักในแผนภาพกำหนดไว้ใน `frontend/src/status.ts`)

## การตัดสินใจในการออกแบบ

- **เลขพัสดุ**: `TH` + สุ่ม 12 ตัวจาก `23456789ABCDEFGHJKLMNPQRSTUVWXYZ` (ตัด 0/O/1/I ที่อ่านสับสน) ด้วย `secrets` ไม่ใช้เลขเรียง เพื่อไม่ให้เดาเลขพัสดุคนอื่นได้ ถ้าชนกับเลขเดิม (UNIQUE) จะสุ่มใหม่เองไม่เกิน 3 ครั้ง
- **Cache-aside สำหรับ `GET /parcels/{id}`**: อ่าน Redis ก่อน ไม่เจอจึงอ่าน DB แล้วเก็บไว้ (key `parcel:{id}`, TTL `CACHE_TTL_SECONDS` default 300 วินาที)
- **ลบ cache หลังเปลี่ยนสถานะ**: หลัง `PATCH` สำเร็จจะลบ key ทิ้ง (ไม่เขียนค่าใหม่ทับ) GET ครั้งถัดไปจึงอ่านจาก DB ซึ่งเป็นค่าล่าสุด ข้อจำกัดที่รู้อยู่: ถ้ามี GET ที่อ่าน DB ก่อน PATCH แต่เขียน cache หลัง PATCH ลบ key ไปแล้ว ค่าเก่าจะค้างใน cache ได้นานสุดเท่า TTL (โอกาสต่ำมาก ยอมรับได้ในขอบเขตนี้) ส่วนรายการ (`GET /parcels`) ไม่ cache เพราะเปลี่ยนตามการแบ่งหน้าและ filter
- **Redis ล่มไม่ทำให้ระบบล่ม (fail-open)**: ถ้า Redis ใช้ไม่ได้ จะ log ไว้แล้วอ่าน DB ต่อ ตั้ง timeout 0.5 วินาทีและไม่ retry เพื่อไม่ให้ request ค้าง
- **กัน request เปลี่ยนสถานะชนกัน**: ใช้ `UPDATE ... WHERE id = :id AND status = :expected RETURNING` ถ้ามีอีก request เปลี่ยนไปก่อน คำสั่งนี้จะไม่เจอแถว และตอบ 409 ให้ผู้ใช้รีเฟรช แทนการเขียนทับกันเงียบๆ
- **HTTP status**: ข้อมูลผิดรูปแบบตอบ 422 (มาตรฐานของ FastAPI) ส่วนข้อมูลถูกรูปแบบแต่ผิดกฎสถานะตอบ 409 Conflict เพราะขัดกับสถานะปัจจุบันของพัสดุ
- **ข้อมูลที่ส่งเกินมา**: ถ้าส่ง `status` หรือ `tracking_number` มาตอนสร้าง จะถูกละเลย สถานะเริ่มต้นเป็น `PENDING` และเลขพัสดุมาจากระบบเสมอ
- **หน้าเว็บ**: ตารางกับแผงจัดการอยู่หน้าเดียวกัน (ไม่ใช้ dialog) จะได้เห็นรายการตลอด เส้นทางสถานะวาดเป็นสถานี มีทางแยก CANCELLED การยกเลิกต้องกดยืนยันก่อน เพราะย้อนกลับไม่ได้

## หมายเหตุ

- Schema สร้างจาก `db/init.sql` ซึ่ง PostgreSQL รันเฉพาะตอน volume ยังว่าง ถ้าแก้ schema ต้องรัน `docker compose down -v` เพื่อลบ volume ก่อน (ข้อมูลจะหายทั้งหมด)
- ไม่มีระบบ login ตามที่ทีมยืนยัน และทำตามขอบเขตโจทย์เท่านั้น ไม่มีแก้ไข/ลบพัสดุหรือค้นหา
- Port: หน้าเว็บ `8080`, backend `8000` ส่วน PostgreSQL และ Redis ไม่เปิดออกนอก Docker
- ค่าใน `.env.example` เป็นค่าสำหรับพัฒนาเท่านั้น

### แนวทางพัฒนาต่อ (ยังไม่ได้ทำ เพราะอยู่นอกขอบเขตโจทย์)

- ใช้ Alembic จัดการ migration แทน `init.sql`
- เก็บประวัติการเปลี่ยนสถานะ (ใคร เมื่อไร จากไหนไปไหน)
- Cursor pagination สำหรับข้อมูลจำนวนมาก
- End-to-end test ของหน้าเว็บ (เช่น Playwright)
