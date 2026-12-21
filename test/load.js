import http from 'k6/http';
import { check, sleep } from 'k6';
import { Trend } from 'k6/metrics';

const homeTime = new Trend('home_duration', true);
const videoTime = new Trend('video_duration', true);

const pause = Number(__ENV.PAUSE || 1);

export const options = {
    vus: 5,
    duration: '30s',
    thresholds: {
        http_req_duration: ['p(95)<1000'],
        http_req_failed: ['rate<0.01'],
        checks: ['rate>0.99']
    }
};

export default function () {
    const home = http.get(
        'http://127.0.0.1:5000/',
        { tags: { name: 'home' } }
    );

    check(home, {
        'Главная доступна': (r) => r.status === 200
    });

    homeTime.add(home.timings.duration);

    const video = http.get(
        'http://127.0.0.1:5000/video/1',
        { tags: { name: 'video' } }
    );

    check(video, {
        'Страница видео доступна': (r) => r.status === 200,
        'Видеоплеер присутствует': (r) =>
            r.body && r.body.includes('class="watch-player"')
    });

    videoTime.add(video.timings.duration);

    const media = http.get(
        'http://127.0.0.1:5000/media/1',
        { tags: { name: 'media' }, responseType: 'none' }
    );

    check(media, {
        'Видеофайл доступен': (r) => r.status === 200
    });

    sleep(pause);
}
