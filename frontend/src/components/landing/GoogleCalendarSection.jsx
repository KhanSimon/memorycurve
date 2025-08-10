import React from "react";
import { useTranslation } from 'react-i18next';
import styles from "../../styles/landing.module.css";

const GoogleCalendarSection = () => {
  const { t } = useTranslation();

  return (
    <section className={styles.googleCalendarSection}>
      <div className={styles.googleCalendarContent}>
        <div className={styles.googleCalendarText}>
          <div className={styles.sectionTitleWithLogo}>
            <img 
              src="/gCalendar.png" 
              alt={t('googleCalendar.image.logo.alt')}
              className={styles.titleLogo}
            />
            <h2>{t('googleCalendar.title')}</h2>
          </div>
          <p>{t('googleCalendar.description')}</p>
          <ul>
            <li>{t('googleCalendar.features.reminders')}</li>
            <li>{t('googleCalendar.features.visualization')}</li>
            <li>{t('googleCalendar.features.availability')}</li>
            <li>{t('googleCalendar.features.access')}</li>
          </ul>
          <p>{t('googleCalendar.conclusion')}</p>
        </div>
        
        <div className={styles.googleCalendarImage}>
          <img 
            src="/calendar.png" 
            alt={t('googleCalendar.image.screenshot.alt')}
            className={styles.sectionImage}
          />
          <p className={styles.imageCaption}>
            {t('googleCalendar.image.screenshot.caption')}
          </p>
        </div>
      </div>
    </section>
  );
};

export default GoogleCalendarSection; 