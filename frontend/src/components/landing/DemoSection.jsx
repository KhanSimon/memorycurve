import React from 'react';
import { useTranslation } from 'react-i18next';
import styles from '../../styles/landing.module.css';

const DemoSection = ({ videoId }) => {
  const { t } = useTranslation();
  
  return (
    <section className={styles.demoSection} id="demo">
      <div className={styles.container}>
        <div className={styles.demoContent}>
          <div className={styles.arrowContainer}>
            <small className={styles.arrowText}>{t('demo.title')}</small>
            <img src="/arrow2.png" alt="Arrow pointing to video" className={styles.arrow} />
          </div>
          <div className={styles.videoContainer}>
            <iframe
              width="100%"
              height="500"
              src={`https://www.youtube.com/embed/${videoId}`}
              title={t('demo.title')}
              frameBorder="0"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          </div>
        </div>
      </div>
    </section>
  );
};

export default DemoSection; 