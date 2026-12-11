# October 14th, 2026: redesigned everything to make it more sleek
So based off a freinds recommendation i had to redesign the whole keyboard by flipping the mcu and making it bottom mount..it was because of that MCU cover being too bulky and ruining the looks...so i first started with the pcb by flipping the mcu and rerouting the pcb then i went to the case and removed that big brick from the top and made it flat...i also added supports for the pcb on the base...that should be all...i think
https://lapse.hackclub.com/timelapse/RB5Q_xvCT_o_
![](/Images/final-kb-design.png)

**Total time spent: 3h 43m**


# 13th November, 2026: Soldered the first row of LEDs
The PCB finally aarrived today (clean AF), the components arrived the day before...so i first sized everthing and after that i soldered a diode, led and socket for one switch and then i soldered all the sk6812 mini e leds on the first row, took a lot of time as its my first time soldering smd parts and at that a small smd part....but im getting the hang of it...and ill prolly regret not recording this session on laspe but oh well
![](/Images/Build/pcb.png)

**Total time spent: ~1h 30m**


# 14th November, 2026: Soldered the first row of hotswappable sockets
so yh as the heading said...i just soldered the first row of sockets....and some extra leds... sorry for the bad pics

https://lapse.hackclub.com/timelapse/1tmA6UTZIFZi
![](/Images/Build/first-row-socket.png)
![](/Images/Build/first-row-sockets2.png)

**Total Time Spent: 1h 54m**


# 15th November, 2026
today i soldered all the outer leds around the pcb and the last row of leds and the pins on the MCU (raspberry pi pico 2....i think) and yh i tested the chain of the outer leds with my ardiuno and although there was a small hiccup i got all the outer leds working (a Big suprise considering my bad soldering skills)....sorry for the bad pics

https://lapse.hackclub.com/timelapse/dHevxIcqgVNq

![](/Images/Build/outer-leds.png)
![](/Images/Build/last-row-leds.png)
![](/Images/Build/mcu-top.png)
![](/Images/Build/mcu-bottom.png)

**Total Time Spent: 3h 04m**

# 17th, November, 2026
today i soldered the 4th row of leds and tested them with different effects using my ardiuno uno and i also soldered the socket for the sapcebar 

https://lapse.hackclub.com/timelapse/o9E2vceCfagJ

![](/Images/Build/fourth-row-of-leds.png)

**Total Time Spent: 2h 4m**

# 20th November, 2026
Well today i wanted to solder the 3rd row of led but my good lead finished and i was stuck with a mid ass lead that doesnt flow well so i just decided to solder the last row of sockets since i dont really need to be that precise
https://lapse.hackclub.com/timelapse/90Von90BJcPd

![](Images/Build/last-row-of-sockets.png)

**Total Timwe Spent: 1h 30m**

# 21st November, 2026
today i decided that since i have my mcu already i should be using it for the testing of leds instead of an ardiuno...and then i ran into a problem that lowk took me like half a day to solve.....the leds wanst coming on...first i checked if the mcu was getting power at alll, which it was, then i used the ardiuno to power the leds and use the rp2350-plus(the name of the mcu) to send the signal...the leds didnt come on.....then i used the rp2350 to power the leds (vcc and gnd) and used the ardiuno to send the signal... the leds then came on...that was how i narrowed the problem down to the rp signal pin.....i then check if the pin was working at all using a multimeter and i got a reading of 3.3v which meant he pin was working....well afer all the front and back the problem was in the code....turns out that for rp2350 controllers you need to put the timings.... this was the timings i used to make it work.....TIMING = (350, 800, 700, 600)....well to bad i didnt record on laspe....well i was kinda locked in on solving that problem

![](Images/Build/timing-code.png)

https://github.com/user-attachments/assets/07dd6368-1f1c-4c14-8590-12c5d0a248e8

**Total Time Spent: 1h 30m**

# 22nd November, 2026
Nothing much today just partially soldered the MCU sockets on the PCB had to stpp because of power issues (sorry the pic isnt that clear)

https://lapse.hackclub.com/timelapse/psFyT5VsPT8J

![](Images/Build/mcu-sockets.png)

**Total Time Spent: 20m**

# 24th November, 2026
today was lockin day....i finished soldering the mcu sockets and then all the remaining leds and sockets... i also did the first row of diodes...and i mounted the mcu on the socket


https://github.com/user-attachments/assets/feeb3adb-cfdb-473e-980a-7b4917b2561c


https://lapse.hackclub.com/timelapse/8mSWkL68XBYz

![](/Images/Build/all-leds-and-sockets.png)

**Total Time Spent: 4h 30m**

# 26th November 2026
today i finished soldering all the diodes and mounted alll the swiches and keycsps (dont mind the power issues)....lowk finding keycaps from a bag full of them is tiring i took like 30 mins just to fing the correct keycaps from the pile

https://lapse.hackclub.com/timelapse/2J4sxTuj7sK-


https://github.com/user-attachments/assets/0afee3bc-b611-4e0b-b8dd-937c50e18289


![](/Images/Build/all-diodes.png)

**Total time Spent: 3h**

# 28th November 2026
i uploaded the firmware and led added new effects using kmk through circuit python...it was all claude (the goat) doing.....i dont know python soo i had to use AI...well its kinda my fault cuz i was planning on using qmk cuz i plan i was going to buy an rp2040 controller but at the last minute i switched to a rp2350 controller and qmk doesnt support it...so yh that was why i switched...ive uploaded the new code and the code for the led effects...even tho it was all AI

![](/Images/Build/kmk-code.png)

https://github.com/user-attachments/assets/4fdf4b79-1ae1-4cc7-bed3-c96c057c7f56

https://github.com/user-attachments/assets/8a523e7b-f2ed-47e4-9c86-c5a7cab59e5e

**Total Time Spent: 5m**

# 4th December, 2026
Ive finished printing the plate and joined them (i splitted it cuz it was too big for the printer)...ive assembled it to the keyboard and everything seems to be working well...as for the base....i dont think ill print it anytime soon (God i nned my own printer 😭🙏)...so i guess im gonna submit like this....i hope you dont mind...
![](/Images/Build/IMG20261211120245.jpg)
![](/Images/Build/IMG20261211120248.jpg)

**Total Time Spent: 30m**


