import psutil
import datetime
import time

from textual.app import App, ComposeResult
from textual.containers import Vertical, Horizontal
from textual.reactive import reactive
from textual.widgets import Header, Footer, Static, DataTable

# psutil.cpu_percent()를 처음 호출할 때 interval을 주거나, None으로 호출한 뒤 잠시 후 다시 호출해야
# 의미있는 값을 얻을 수 있습니다. Textual 앱에서는 set_interval을 사용하므로 괜찮습니다.
# 첫 번째 값은 비교 기준이 없으므로 0이 될 수 있습니다.
psutil.cpu_percent(interval=None) # 초기 호출

class SystemStats(Static):
    """시스템 전반의 통계를 표시하는 위젯"""
    total_cpu_usage = reactive(0.0)
    total_mem_percent = reactive(0.0)
    mem_used_gb = reactive(0.0)
    mem_total_gb = reactive(0.0)
    uptime_str = reactive("N/A")
    task_count = reactive(0)
    load_avg = reactive((0.0, 0.0, 0.0))

    def on_mount(self) -> None:
        """위젯이 마운트될 때 타이머 설정"""
        self.update_stats() # 초기 업데이트
        self.set_interval(1, self.update_stats) # 1초마다 업데이트

    def update_stats(self) -> None:
        """시스템 통계 업데이트"""
        self.total_cpu_usage = psutil.cpu_percent(interval=None)

        mem = psutil.virtual_memory()
        self.mem_total_gb = mem.total / (1024**3)
        self.mem_used_gb = mem.used / (1024**3)
        self.total_mem_percent = mem.percent

        uptime_seconds = time.time() - psutil.boot_time()
        self.uptime_str = str(datetime.timedelta(seconds=int(uptime_seconds)))

        self.task_count = len(psutil.pids())
        try:
            self.load_avg = psutil.getloadavg() # Linux/macOS, Windows에서는 psutil.Error 발생
        except psutil.Error:
            self.load_avg = (-1.0, -1.0, -1.0) # 지원 안 함 표시


    def render(self) -> str:
        load_1, load_5, load_15 = self.load_avg
        load_str = f"Load Avg: {load_1:.2f}, {load_5:.2f}, {load_15:.2f}"
        if load_1 < 0: # getloadavg가 지원되지 않는 경우
            load_str = "Load Avg: N/A"

        return (
            f"Time: {datetime.datetime.now().strftime('%H:%M:%S')}  Uptime: {self.uptime_str}\n"
            f"Tasks: {self.task_count} total  {load_str}\n"
            f"CPU: [{self.generate_bar(self.total_cpu_usage, 20)}] {self.total_cpu_usage:>5.1f}% \n"
            f"Mem: [{self.generate_bar(self.total_mem_percent, 20)}] {self.mem_used_gb:>5.1f}G / {self.mem_total_gb:.1f}G ({self.total_mem_percent:.1f}%)"
        )

    def generate_bar(self, percent: float, width: int) -> str:
        filled_width = int(percent / 100 * width)
        bar = '❚' * filled_width + ' ' * (width - filled_width)
        return bar

class ProcessTable(DataTable):
    """프로세스 목록을 표시하는 DataTable"""
    sort_column_key = reactive("cpu_percent")
    sort_reverse = reactive(True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cursor_type = "row" # 행 전체 하이라이트
        self.zebra_stripes = True # 격자 무늬

    def on_mount(self) -> None:
        self.add_columns("PID", "USER", "%CPU", "%MEM", "STATUS", "COMMAND")
        self.update_processes()
        self.set_interval(2, self.update_processes) # 2초마다 프로세스 목록 업데이트

    def get_process_data(self):
        processes = []
        # 시스템 전체 CPU 사용량을 먼저 호출하여 각 프로세스 CPU 사용량 계산의 기준 설정
        psutil.cpu_percent(interval=None)

        for proc in psutil.process_iter(['pid', 'name', 'username', 'cpu_percent', 'memory_percent', 'status', 'cmdline', 'create_time']):
            try:
                p_info = proc.info
                # cmdline이 리스트일 수 있으므로 문자열로 변환
                p_info['cmdline'] = ' '.join(p_info['cmdline']) if p_info['cmdline'] else p_info['name']
                # CPU 사용량은 interval 없이 호출하여 마지막 시스템 전체 호출 대비 사용량 계산
                p_info['cpu_percent'] = proc.cpu_percent(interval=None)
                processes.append(p_info)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        return processes

    def update_processes(self) -> None:
        processes = self.get_process_data()

        # 정렬
        def sort_key_func(p):
            val = p.get(self.sort_column_key, 0)
            # cpu_percent, memory_percent는 숫자형, 나머지는 문자열로 간주 (PID는 숫자지만 문자열로 취급해도 무방)
            if self.sort_column_key in ['cpu_percent', 'memory_percent', 'pid']:
                return val if isinstance(val, (int, float)) else 0
            return str(val).lower() # 문자열 정렬 시 대소문자 무시

        try:
            sorted_processes = sorted(processes, key=sort_key_func, reverse=self.sort_reverse)
        except TypeError: # 혼합된 타입 정렬 시 오류 방지
             sorted_processes = processes # 정렬 실패 시 원본 사용

        self.clear() # 이전 데이터 지우기

        for p_info in sorted_processes:
            try:
                # 너무 긴 커맨드 라인은 자르기
                cmd = p_info.get('cmdline', 'N/A')
                if len(cmd) > 70:
                    cmd = cmd[:67] + "..."

                self.add_row(
                    str(p_info.get('pid', 'N/A')),
                    str(p_info.get('username', 'N/A'))[:10], # 사용자명 길이 제한
                    f"{p_info.get('cpu_percent', 0.0):>5.1f}",
                    f"{p_info.get('memory_percent', 0.0):>5.1f}",
                    str(p_info.get('status', 'N/A'))[:10], # 상태 길이 제한
                    cmd,
                    key=str(p_info.get('pid')) # 행의 고유 키
                )
            except Exception:
                # 개별 행 추가 오류 발생 시 건너뜀 (예: 프로세스가 갑자기 사라진 경우)
                pass


class TopApp(App):
    """Textual 기반 Top과 유사한 애플리케이션"""

    TITLE = "Textual Top"
    CSS_PATH = None # CSS 파일이 있다면 경로 지정 (예: "top_app.css")
    # 기본 CSS (필요시 사용)
    # DEFAULT_CSS = """
    # Screen {
    #     layout: vertical;
    # }
    # SystemStats {
    #     dock: top;
    #     height: auto;
    #     padding: 0 1;
    #     border-bottom: solid $primary-background-lighten-2;
    # }
    # ProcessTable {
    #     /* DataTable은 남은 공간을 채움 */
    # }
    # """

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("c", "sort_cpu", "Sort CPU"),
        ("m", "sort_mem", "Sort MEM"),
        ("p", "sort_pid", "Sort PID"),
        ("n", "sort_name", "Sort Name"), # COMMAND(name)로 정렬
    ]

    def compose(self) -> ComposeResult:
        yield Header()
        yield SystemStats()
        yield ProcessTable() # DataTable 위젯 사용
        yield Footer()

    def action_sort_by_key(self, column_key: str):
        table = self.query_one(ProcessTable)
        if table.sort_column_key == column_key:
            table.sort_reverse = not table.sort_reverse
        else:
            table.sort_column_key = column_key
            table.sort_reverse = True # 기본적으로 내림차순
        table.update_processes() # 정렬 후 즉시 업데이트

    def action_sort_cpu(self) -> None:
        self.action_sort_by_key("cpu_percent")

    def action_sort_mem(self) -> None:
        self.action_sort_by_key("memory_percent")

    def action_sort_pid(self) -> None:
        self.action_sort_by_key("pid")
        # PID는 오름차순이 더 자연스러울 수 있음
        # table = self.query_one(ProcessTable)
        # if table.sort_column_key == "pid": # PID로 이미 정렬된 경우 순서만 반전
        #     table.sort_reverse = not table.sort_reverse
        # else: # 다른 기준으로 정렬되어 있었다면 PID 오름차순으로 시작
        #     table.sort_column_key = "pid"
        #     table.sort_reverse = False
        # table.update_processes()


    def action_sort_name(self) -> None: # COMMAND(name)로 정렬
        table = self.query_one(ProcessTable)
        if table.sort_column_key == "cmdline":
            table.sort_reverse = not table.sort_reverse
        else:
            table.sort_column_key = "cmdline"
            table.sort_reverse = False # 이름은 오름차순이 자연스러움
        table.update_processes()


if __name__ == "__main__":
    app = TopApp()
    app.run()