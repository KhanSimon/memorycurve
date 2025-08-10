import React from "react";
import { useTranslation } from 'react-i18next';
import styles from "../../styles/landing.module.css";

const NotificationsSection = () => {
  const { t } = useTranslation();

  return (
    <section className={styles.notificationsSection}>
      <div className={styles.notificationsContent}>
        <div className={styles.notificationsImage}>
          <img 
            src="/notification.png" 
            alt={t('notifications.image.alt')}
            className={styles.sectionImage}
          />
          <p className={styles.imageCaption}>
            {t('notifications.image.caption')}
          </p>
        </div>

        <div className={styles.notificationsText}>
          <h2>{t('notifications.title')}</h2>
          <p>{t('notifications.description')}</p>
          <ul>
            <li>{t('notifications.features.channels')}</li>
            <li>{t('notifications.features.adaptive')}</li>
            <li>{t('notifications.features.scheduling')}</li>
            <li>{t('notifications.features.adjustments')}</li>
          </ul>
          <p>{t('notifications.conclusion')}</p>
        </div>
      </div>
    </section>
  );
};

export default NotificationsSection; 