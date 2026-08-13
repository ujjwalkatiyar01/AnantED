'use client';

import * as React from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { cn } from '@/lib/utils';

interface ImageSliderProps extends React.HTMLAttributes<HTMLDivElement> {
  images: string[];
  interval?: number;
  /** Alt text per slide. Falls back to a generic label. */
  alts?: string[];
}

const ImageSlider = React.forwardRef<HTMLDivElement, ImageSliderProps>(
  ({ images, interval = 5000, alts, className, ...props }, ref) => {
    const [currentIndex, setCurrentIndex] = React.useState(0);
    const [paused, setPaused] = React.useState(false);

    React.useEffect(() => {
      // Respect the OS reduced-motion setting: auto-advancing imagery is
      // exactly the kind of motion that setting exists to stop.
      const reduced =
        typeof window !== 'undefined' &&
        window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (reduced || paused || images.length < 2) return;

      const timer = setInterval(() => {
        setCurrentIndex((prevIndex) => (prevIndex === images.length - 1 ? 0 : prevIndex + 1));
      }, interval);

      return () => clearInterval(timer);
    }, [images, interval, paused]);

    return (
      <div
        ref={ref}
        className={cn('relative h-full w-full overflow-hidden bg-background', className)}
        onMouseEnter={() => setPaused(true)}
        onMouseLeave={() => setPaused(false)}
        {...props}
      >
        <AnimatePresence initial={false}>
          <motion.img
            key={currentIndex}
            src={images[currentIndex]}
            alt={alts?.[currentIndex] ?? `Slide ${currentIndex + 1}`}
            initial={{ opacity: 0, x: 50 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -50 }}
            transition={{ duration: 0.8, ease: 'easeInOut' }}
            className="absolute left-0 top-0 h-full w-full object-cover"
          />
        </AnimatePresence>

        <div className="absolute bottom-4 left-1/2 flex -translate-x-1/2 gap-2">
          {images.map((_, index) => (
            <button
              key={index}
              type="button"
              onClick={() => setCurrentIndex(index)}
              className={cn(
                'h-2 w-2 rounded-full transition-colors duration-300',
                currentIndex === index ? 'bg-white' : 'bg-white/50 hover:bg-white',
              )}
              aria-label={`Go to slide ${index + 1}`}
              aria-current={currentIndex === index}
            />
          ))}
        </div>
      </div>
    );
  },
);

ImageSlider.displayName = 'ImageSlider';

export { ImageSlider };
