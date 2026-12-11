        async def timeout_loop():
            while not stop_flag["v"]:
                await asyncio.sleep(1)
                if speaking["v"]:
                    last_activity["t"] = time.monotonic()
                    continue
                if time.monotonic() - last_activity["t"] >= FOLLOWUP:
                    print("10s inactivity -> STANDBY", flush=True)
                    show_state("STANDBY")
                    stop_flag["v"] = True
                    break

        async def button_monitor():
            hold_start = None
            while not stop_flag["v"]:
                pressed = not button.is_pressed
                if pressed:
                    if hold_start is None:
                        hold_start = time.monotonic()
                    elif time.monotonic() - hold_start >= 2.0:
                        print("HOLD detected - shutting down", flush=True)
                        show_state("SHUTDOWN")
                        os.system("sudo shutdown -h now")
                        await asyncio.sleep(5)
                        hold_start = None
                else:
                    if hold_start is not None and time.monotonic() - hold_start < 2.0:
                        print("Button pressed - ending conversation", flush=True)
                        end_requested["v"] = True
                    hold_start = None
                await asyncio.sleep(0.05)

        await asyncio.gather(capture_loop(), receive_loop(), timeout_loop(), button_monitor())
        if proc["p"] is not None:
            proc["p"].terminate()
        print("CONVERSATION ENDED", flush=True)

async def main():
    show_state("STANDBY")
    print("STANDBY - press button (GPIO17) to start", flush=True)
    while True:
        pressed = not button.is_pressed
        if pressed:
            print("Button pressed - starting conversation", flush=True)
            show_state("STARTING")
            await run_conversation()
            show_state("STANDBY")
            print("STANDBY - press button to start again", flush=True)
            while not button.is_pressed is False:
                await asyncio.sleep(0.1)
            await asyncio.sleep(0.5)
        await asyncio.sleep(0.1)

asyncio.run(main())