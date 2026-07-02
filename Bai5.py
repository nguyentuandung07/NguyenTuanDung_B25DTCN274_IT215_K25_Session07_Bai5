from fastapi import FastAPI, Request, HTTPException, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from datetime import datetime
import traceback

app = FastAPI(title="Order Management API")

# 1. Cơ sở dữ liệu giả lập (In-memory DB)
orders_db = [
    {"id": 1, "code": "SP001", "status": "PENDING"},
    {"id": 2, "code": "SP002", "status": "DELIVERED"},
]


# 2. Hàm tiện ích: Đóng gói API Contract (Unified Envelope)
def create_unified_response(
    status_code: int, message: str, data: any, error: any, request: Request
) -> dict:
    """Hàm chuẩn hóa dữ liệu trả về với đúng 6 trường bắt buộc"""
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": datetime.now().isoformat(),
        "path": request.url.path,
    }


# Xử lý lỗi 1: Lỗi Validation (RequestValidationError)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    content = create_unified_response(
        status_code=status_code,
        message="Dữ liệu đầu vào không hợp lệ",
        data=None,
        error=exc.errors(),  # Trả về chi tiết lỗi của FastAPI
        request=request,
    )
    return JSONResponse(status_code=status_code, content=content)


# Xử lý lỗi 2: Lỗi nghiệp vụ chủ động (HTTPException)
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    content = create_unified_response(
        status_code=exc.status_code,
        message=exc.detail,
        data=None,
        error=exc.detail,
        request=request,
    )
    return JSONResponse(status_code=exc.status_code, content=content)


# Xử lý lỗi 3: Lỗi hệ thống bất ngờ (Runtime Exception)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    # Log lỗi chi tiết ra console cho Backend Developer kiểm tra
    print(f"Lỗi hệ thống: {traceback.format_exc()}")

    content = create_unified_response(
        status_code=status_code,
        message="Lỗi hệ thống nội bộ, vui lòng thử lại sau.",
        data=None,
        error="Internal Server Error",  # Che giấu stack trace đối với Client
        request=request,
    )
    return JSONResponse(status_code=status_code, content=content)


# 4. API ENDPOINT: Hủy đơn hàng
@app.delete("/orders/{order_id}")
async def cancel_order(order_id: int, request: Request):
    # Tìm kiếm đơn hàng
    target_order = next((order for order in orders_db if order["id"] == order_id), None)

    # Trường hợp 1: Không tìm thấy (404)
    if not target_order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy đơn hàng với ID: {order_id}",
        )

    # Trường hợp 2: Đơn hàng đã giao, không thể hủy (400)
    if target_order["status"] == "DELIVERED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không thể hủy đơn hàng đã ở trạng thái DELIVERED",
        )

    # Trường hợp 3: Thành công - Soft delete
    if target_order["status"] == "PENDING":
        target_order["status"] = "CANCELLED"

        # Đóng gói dữ liệu thành công
        response_data = create_unified_response(
            status_code=status.HTTP_200_OK,
            message="Hủy đơn hàng thành công",
            data=target_order,
            error=None,
            request=request,
        )
        return JSONResponse(status_code=status.HTTP_200_OK, content=response_data)
