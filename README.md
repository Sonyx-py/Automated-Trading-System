# Automated IQ Option Trading System

A lightweight automated trading system built with Python and the community-maintained [Sonyx-py/iqoptionapi-latest-version](https://github.com/Sonyx-py/iqoptionapi-latest-version) client.

The system connects to IQ Option, checks and reports existing positions, builds the current portfolio, searches configured instrument groups for trading opportunities, and runs automatically at scheduled times. It is intentionally simple to modify, so you can fine-tune the instruments, strategy rules, notifications, and execution frequency.

> [!WARNING]
> Automated trading involves substantial financial risk. This project is provided for educational and development purposes only. Test changes with an IQ Option practice account before considering real funds. The current entry script selects the `REAL` balance by default.

## Features

- Connects to IQ Option using credentials stored in environment variables.
- Uses the updated IQ Option API maintained in `Sonyx-py/iqoptionapi-latest-version`.
- Checks open positions and produces reports or notifications.
- Scans separate stock, cryptocurrency, Asian-market, European-market, and other configured instrument groups.
- Runs cryptocurrency checks every day and the configured market groups on weekdays.
- Supports scheduled execution at multiple times each day.
- Includes diagnostic `print` statements to make debugging easier.
- Keeps trading operations separated inside the `Trader` package.

## Project Structure

```text
.
├── trader.py
├── requirements.txt
└── Trader/
    ├── asian.py
    ├── checker_n_notify.py
    ├── coins.py
    ├── financial.py
    ├── find_and_activate.py
    ├── italiano.py
    ├── notification.py
    ├── technicals.py
    └── trumpinstruments.py
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `trader.py` | Main entry point. Connects to IQ Option, checks positions, gets the portfolio, scans instruments, logs out, and controls scheduled execution. |
| `Trader/asian.py` | Defines the configured Asian-market instruments. |
| `Trader/checker_n_notify.py` | Checks open positions and prepares or sends position reports. |
| `Trader/coins.py` | Defines the configured cryptocurrency instruments. |
| `Trader/financial.py` | Contains financial calculations or account/trade-related helpers used by the strategy. |
| `Trader/find_and_activate.py` | Searches for qualifying trades, activates them, and retrieves the current portfolio. |
| `Trader/italiano.py` | Defines the configured German/Italian or wider European-market instruments. |
| `Trader/notification.py` | Handles trading notifications and related messaging. |
| `Trader/technicals.py` | Contains technical-analysis calculations and trading-signal logic. |
| `Trader/trumpinstruments.py` | Defines the instruments grouped under the project's Trump-related instrument list. |

> The descriptions above follow the module names and the imports used by `trader.py`. Update them if a module has a more specialised responsibility in your implementation.

## Requirements

- Python **3.9**
- Git
- An IQ Option account
- Network access to IQ Option
- The packages listed in `requirements.txt`
- The updated `iqoptionapi` repository

## Installation

### 1. Clone this project

```bash
git clone <THIS_PROJECT_REPOSITORY_URL>
cd <THIS_PROJECT_DIRECTORY>
```

Replace the placeholders with this project's GitHub URL and local directory name.

### 2. Create a Python 3.9 virtual environment

#### Linux or macOS

```bash
python3.9 -m venv .venv
source .venv/bin/activate
```

#### Windows PowerShell

```powershell
py -3.9 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Upgrade pip

```bash
python -m pip install --upgrade pip
```

### 4. Install the project dependencies

```bash
pip install -r requirements.txt
```

### 5. Install the updated IQ Option API

If it is not already installed directly by `requirements.txt`, install it from GitHub:

```bash
pip install "git+https://github.com/Sonyx-py/iqoptionapi-latest-version.git"
```

To confirm that the package is available:

```bash
python -c "from iqoptionapi.stable_api import IQ_Option; print('iqoptionapi installed successfully')"
```

## Configuration

The application reads IQ Option credentials from the following environment variables:

- `IQ_EMAIL`
- `IQ_PASSWORD`

Do not hard-code credentials or commit them to Git.

### Linux or macOS

```bash
export IQ_EMAIL="your-email@example.com"
export IQ_PASSWORD="your-password"
```

### Windows PowerShell

```powershell
$env:IQ_EMAIL="your-email@example.com"
$env:IQ_PASSWORD="your-password"
```

For persistent local configuration, you can use a `.env` file only if your startup code loads it, for example with `python-dotenv`. Ensure `.env` is included in `.gitignore`:

```dotenv
IQ_EMAIL=your-email@example.com
IQ_PASSWORD=your-password
```

## Practice and Real Balances

The current `create_iq()` function contains:

```python
iq.change_balance("REAL")
```

For safer testing, change it to:

```python
iq.change_balance("PRACTICE")
```

Always validate strategy changes, order sizes, timing, instrument availability, and error handling against the practice balance first.

## Running the System

Run the scheduler with:

```bash
python trader.py
```

The program remains active, checks for pending jobs once per second, and runs the trading workflow at the configured times.

To run the workflow once during development, temporarily call `runner()` directly rather than starting the scheduler. Avoid leaving both approaches enabled at the same time.

## Default Schedule

The current schedule in `trader.py` is:

| Runtime | Commented intention |
|---|---|
| `02:30` | Scheduled run |
| `10:20` | Scheduled run |
| `14:00` | 15:00 Nigeria time, according to the source comment |
| `19:30` | 20:30 Nigeria time, according to the source comment |

The `schedule` package uses the machine's local time. Check the server timezone before deployment, especially on PythonAnywhere, a VPS, Docker, or a cloud host.

To change the frequency, edit `schedule_daily_task()`:

```python
schedule.every().day.at("14:00").do(task_func)
```

For example, to run every 30 minutes:

```python
schedule.every(30).minutes.do(task_func)
```

## Trading Flow

Each scheduled run performs the following steps:

1. Reads `IQ_EMAIL` and `IQ_PASSWORD` from the environment.
2. Connects to IQ Option and retries selected connection errors.
3. Selects the configured account balance.
4. Checks and reports existing positions.
5. Retrieves the current portfolio.
6. On weekdays, scans the configured European, Asian, and Trump-related instrument groups.
7. Scans cryptocurrency instruments every day.
8. Logs out and prints the total runtime.

## Customisation

### Change the instruments

Edit the relevant list in the `Trader` package:

- Asian markets: `Trader/asian.py`
- Cryptocurrencies: `Trader/coins.py`
- German/Italian or European markets: `Trader/italiano.py`
- Trump-related group: `Trader/trumpinstruments.py`

### Change strategy rules

Review `Trader/technicals.py`, `Trader/financial.py`, and `Trader/find_and_activate.py`. Test one change at a time and use existing diagnostic output to trace signal generation and trade activation.

### Change notifications

Update `Trader/notification.py` and `Trader/checker_n_notify.py`, including any provider credentials, destination IDs, or message formatting required by your notification channel.

### Change market-day behaviour

The current `is_weekday()` check treats Monday through Friday as trading days. It does not account for exchange holidays, early closes, instrument-specific sessions, or temporary IQ Option availability.

## Debugging

The project contains `print` statements to expose connection status, trading decisions, and execution time. When troubleshooting:

1. Confirm the virtual environment is active.
2. Confirm Python reports version 3.9 with `python --version`.
3. Confirm both environment variables are set.
4. Confirm `iqoptionapi` imports successfully.
5. Start with `PRACTICE` mode.
6. Run `runner()` once before enabling the continuous scheduler.
7. Check whether each configured instrument is currently available through IQ Option.
8. Review the last printed message before an exception.

For long-running deployments, replace or supplement `print` with Python's `logging` module and use rotating log files.

## Common Problems

### `ModuleNotFoundError: No module named 'iqoptionapi'`

Activate the correct environment and install the maintained repository:

```bash
pip install "git+https://github.com/Sonyx-py/iqoptionapi-latest-version.git"
```

### Credentials are `None`

Set `IQ_EMAIL` and `IQ_PASSWORD` in the same shell or service environment used to start `trader.py`.

### The script runs but no jobs execute

Check the host machine's timezone and compare its current time with the values in `schedule_daily_task()`.

### An instrument does not trade

Its name may have changed, it may be closed, or it may not be available for the selected account or region. Verify instrument availability before changing the strategy logic.

### Continuous connection retries

Check credentials, network access, upstream API changes, and whether the installed package came from the maintained repository. Consider adding a delay and a retry limit to avoid a tight retry loop.

## Security and Reliability Notes

- Never commit IQ Option credentials, notification tokens, or `.env` files.
- Use the `PRACTICE` balance while developing.
- Add maximum position size, maximum daily loss, and maximum concurrent-trade limits before using real funds.
- Add a delay and maximum-attempt policy to the connection retry loop.
- Catch unexpected exceptions around each scheduled job so one failure does not stop the scheduler.
- Confirm the selected balance explicitly before every trade.
- Third-party APIs can break when the platform changes its private endpoints or WebSocket behaviour.

## Disclaimer

This software is not financial advice and does not guarantee profit. Trading can result in partial or total loss of funds. You are responsible for reviewing the code, validating the strategy, complying with the terms of the services you use, and determining whether automated trading is permitted in your jurisdiction and account.

## Contributing

Contributions and fine-tuning are welcome. Useful improvements include:

- Additional or updated instrument catalogues
- Better retry and reconnection handling
- Structured logging
- Automated tests
- Exchange-calendar support
- Configurable risk controls
- Strategy backtesting
- Notification-provider documentation

When submitting changes, avoid including credentials, account identifiers, or private trading history.
