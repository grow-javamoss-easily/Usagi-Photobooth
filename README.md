Hello! This has been my winter break project and I'm so glad I'm finally uploading it on GitHub :D

I kept seeing these brainrot facial-expression-detection projects with mediapipe on my TikTok and wanted to have a go with it. I figured it out within 
a day or two since there were so many documentation on it so I tried to give myself a little bit of a challenge, and with the undying love I had for my
beloved fatty Usagi from hit Japanese TV show Chiikawa, I made this photobooth! This project also inspired by @/nashallery on Instagram. 

For the backend, I used OpenCV and MediaPipe to build the main gesture detection code and utilized Flask as my web framework. I can't thank Gemini enough
for helping me figure out the 'download-strip' portion of my Python code. Designing the frontend and writing JavaScript I found nicer in comparison, though
using await fetch and async functions were definitely out of my comfort zone. 

The only way you can run this photobooth is if you setup everything on your computer unfortunately, since the OpenCV function call cv2.VideoCapture(0) is run locally.
I'm pretty sure you can tweak it so it finds an external webcam, but that still means you would have to run it on your own device. Also, MediaPipe only works
on Python versions below 13.0.xx so you would have to setup a venv and everything as well. It's pretty sucky that I can't deploy it anywhere but I'll try to document
it as much as I can! I have a demo up (hopefully in a couple days) on my Instagram @/grow_javamoss_easily so definitely check that out <3 

