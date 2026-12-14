"""Chương trình menu dòng lệnh hàng đợi thanh toán MoMo. Chạy: python main.py"""
from thanh_toan import make_queue, money, submit, process, bench_drain, memory_report

SIZES = (20000, 40000, 80000)


def show_menu():
    """Có sẵn. In menu chính."""
    print()
    print("===== MOMO - HÀNG ĐỢI THANH TOÁN =====")
    print("1. Xem hàng đợi")
    print("2. Gửi yêu cầu")
    print("3. Xử lý yêu cầu")
    print("4. Đo ba cách cài hàng đợi")
    print("5. Thoát")


def main():
    """Vòng lặp menu: đọc lựa chọn 1-5; lỗi dữ liệu in "Lỗi: <thông báo>"."""
    queue = make_queue()
    while True:
        show_menu()
        choice = input("Chọn chức năng (1-5): ")
        match(choice):
            case "1":
                for code, phone, amount in queue.requests:
                    print(f"{code} | {phone} | {money(amount)}")

                print(f"Đang chờ: {len(queue.requests)} yêu cầu")
            case "2":
                try:
                    phone_saw = input("Số điện thoại: ")
                    amount_saw = input("Số tiền: ")

                    id, phone, amount = submit(queue, phone_saw, amount_saw)
                except ValueError as error:
                    print(f"Lỗi: {error}")
                    
                print(f"Đã nhận {id}: {money(amount)}.")
            case "3":
                try:
                    k_saw = input("Số yêu cầu: ")
                    result = process(queue, k_saw)
                except ValueError as error:
                    print(f"Lỗi: {error}")
                
                for code, phone, amount in result:
                    print(f"Đã xử lý {code}: {money(amount)}")
            case "4":
                print(f"{"n":^6} | {"list.pop(0) (ms)":^16} | {"LinkedQueue (ms)":^16} | {"deque (ms)":^10}")
                rows = bench_drain(SIZES)
                for row in rows:
                    print(f"{row[0]:^6} | {row[1]:^16.1f} | {row[2]:^16.1f} | {row[3]:^10.1f}")

                list, dq = memory_report(SIZES[-1])
                print(f"{SIZES[-1]} phần tử: list {list:.0f} byte, deque {dq:.0f} byte")
            case "5":
                print("MoMo cảm ơn bạn!")
                break
            case _:
                print("Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.")


if __name__ == "__main__":
    main()
