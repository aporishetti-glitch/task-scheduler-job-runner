import threading, time, json
from datetime import datetime

class Job:
    def __init__(self, job_id, name, func, interval):
        self.id = job_id
        self.name = name
        self.func = func
        self.interval = interval          # seconds
        self.next_run = time.time() + interval
        self.paused = False
        self.runs = 0
        self.failures = 0
        self.last_status = "NEVER_RUN"

class JobRunner:
    def __init__(self):
        self.jobs = {}
        self.logs = []
        self._id = 0
        self._running = False

    # ---- cron job management ----
    def add_job(self, name, func, interval):
        self._id += 1
        self.jobs[self._id] = Job(self._id, name, func, interval)
        return self._id

    def remove_job(self, job_id):
        self.jobs.pop(job_id, None)

    def pause_job(self, job_id):
        self.jobs[job_id].paused = True

    def resume_job(self, job_id):
        self.jobs[job_id].paused = False

    # ---- task execution ----
    def _execute(self, job):
        start = datetime.now()
        try:
            job.func()
            job.last_status = "SUCCESS"
        except Exception as e:
            job.last_status = f"FAILED: {e}"
            job.failures += 1
        job.runs += 1
        self.logs.append({
            "job": job.name,
            "time": start.strftime("%Y-%m-%d %H:%M:%S"),
            "status": job.last_status,
        })

    def _loop(self):
        while self._running:
            now = time.time()
            for job in list(self.jobs.values()):
                if not job.paused and now >= job.next_run:
                    threading.Thread(target=self._execute, args=(job,)).start()
                    job.next_run = now + job.interval
            time.sleep(1)

    def start(self):
        self._running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._running = False

    # ---- monitoring ----
    def status(self):
        print(f"\n{'ID':<4}{'Name':<15}{'Runs':<6}{'Fails':<7}{'Status':<20}{'State'}")
        for j in self.jobs.values():
            state = "PAUSED" if j.paused else "ACTIVE"
            print(f"{j.id:<4}{j.name:<15}{j.runs:<6}{j.failures:<7}{j.last_status:<20}{state}")

    def save_logs(self, path="job_logs.json"):
        with open(path, "w") as f:
            json.dump(self.logs, f, indent=2)


# ---- demo jobs ----
def say_hello():
    print("Hello from job!")

def backup():
    print("Backup running...")

def bad_job():
    raise ValueError("Something went wrong")

if __name__ == "__main__":
    runner = JobRunner()
    runner.add_job("Hello", say_hello, 2)
    runner.add_job("Backup", backup, 5)
    runner.add_job("BadJob", bad_job, 7)
    runner.start()

    time.sleep(16)
    runner.pause_job(1)
    time.sleep(6)
    runner.status()
    runner.save_logs()
    runner.stop()
