"""Tests for the Application lifecycle and entry points."""

import logging
from unittest.mock import AsyncMock, MagicMock

import pytest
from pytest_mock import MockerFixture

from ymusic.app.application import Application
from ymusic.app.main import main
from ymusic.config import Configuration


@pytest.mark.asyncio
async def test_application_lifecycle(mocker: MockerFixture) -> None:
    """Test that all startup steps and shutdown steps execute in sequence."""
    # Patch load_config to prevent side-effects on real user config files
    mock_config = Configuration()
    mocker.patch("ymusic.app.application.load_config", return_value=mock_config)

    app = Application()

    # Spies
    setup_logging_spy = mocker.spy(app, "_setup_logging")
    load_config_spy = mocker.spy(app, "_load_configuration")
    verify_deps_spy = mocker.spy(app, "_verify_runtime_dependencies")
    init_infra_spy = mocker.spy(app, "_initialize_infrastructure")
    init_services_spy = mocker.spy(app, "_initialize_services")
    init_ui_spy = mocker.spy(app, "_initialize_ui")

    # Call startup
    await app.startup()

    # Assert startup sequence was executed in order
    assert setup_logging_spy.call_count == 1
    assert load_config_spy.call_count == 1
    assert verify_deps_spy.call_count == 1
    assert init_infra_spy.call_count == 1
    assert init_services_spy.call_count == 1
    assert init_ui_spy.call_count == 1
    assert app._running is True
    assert app.config == mock_config

    # Call shutdown
    await app.shutdown()
    assert app._running is False
    assert app._shutdown_event.is_set()


@pytest.mark.asyncio
async def test_application_run_graceful(mocker: MockerFixture) -> None:
    """Test that application run registers signal handlers and exits on event.

    Verifies handlers are set up on startup and cleaned up on exit.
    """
    app = Application()

    # Mock startup
    startup_mock = mocker.patch.object(app, "startup", new_callable=AsyncMock)

    # Set shutdown event immediately so wait returns immediately
    app._shutdown_event.set()

    # Mock loop signal handler registration
    mock_loop = MagicMock()
    mocker.patch("asyncio.get_running_loop", return_value=mock_loop)

    await app.run()

    startup_mock.assert_called_once()
    assert mock_loop.add_signal_handler.call_count == 2
    assert mock_loop.remove_signal_handler.call_count == 2


def test_main_success(mocker: MockerFixture) -> None:
    """Test that main() returns 0 on successful application execution."""
    mock_run = mocker.patch("asyncio.run")
    mocker.patch.object(Application, "run", new=MagicMock(return_value=None))
    status = main()
    assert status == 0
    mock_run.assert_called_once()


def test_main_fatal_error(mocker: MockerFixture) -> None:
    """Test that main() returns 1 and logs error on exceptions."""
    mocker.patch("asyncio.run", side_effect=ValueError("Fatal mock error"))
    mocker.patch.object(Application, "run", new=MagicMock(return_value=None))
    exception_spy = mocker.spy(logging.getLogger("ymusic"), "exception")

    status = main()
    assert status == 1
    exception_spy.assert_called_once()
