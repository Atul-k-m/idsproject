import localFont from 'next/font/local'

export const grift = localFont({
    src: [
        { path: '../public/grift-geometric-typeface/grift-thin.ttf', weight: '100', style: 'normal' },
        { path: '../public/grift-geometric-typeface/grift-extralight.ttf', weight: '200', style: 'normal' },
        { path: '../public/grift-geometric-typeface/grift-light.ttf', weight: '300', style: 'normal' },
        { path: '../public/grift-geometric-typeface/grift-regular.ttf', weight: '400', style: 'normal' },
        { path: '../public/grift-geometric-typeface/grift-medium.ttf', weight: '500', style: 'normal' },
        { path: '../public/grift-geometric-typeface/grift-semibold.ttf', weight: '600', style: 'normal' },
        { path: '../public/grift-geometric-typeface/grift-bold.ttf', weight: '700', style: 'normal' },
        { path: '../public/grift-geometric-typeface/grift-extrabold.ttf', weight: '800', style: 'normal' },
        { path: '../public/grift-geometric-typeface/grift-black.ttf', weight: '900', style: 'normal' },
    ],
    variable: '--font-grift',
    display: 'swap',
})
