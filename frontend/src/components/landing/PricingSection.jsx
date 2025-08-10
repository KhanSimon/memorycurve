import React from "react";
import { Link } from "react-router-dom";
import { useTranslation } from 'react-i18next';
import styles from "../../styles/landing.module.css";

const PricingSection = ({ id }) => {
  const { t } = useTranslation();

  return (
    <section className={styles.pricingSection} id={id}>
      <h2>{t('pricing.title')}</h2>

      <p className={styles.pricingIntro}>
        {t('pricing.intro')}
      </p>
      
      <div className={styles.pricingContainer}>
        <div className={`${styles.pricingCard} ${styles.free}`}>
          <h3>{t('pricing.free.title')}</h3>
          <p className={styles.price}>{t('pricing.free.price')}</p>
          <p className={styles.period}>{t('pricing.free.period')}</p>
          
          <ul className={styles.features}>
            <li>{t('pricing.free.features.subjects')}</li>
            <li>{t('pricing.free.features.algorithm')}</li>
            <li>{t('pricing.free.features.customization')}</li>
            <li>{t('pricing.free.features.tracking')}</li>
          </ul>
          
          <Link to="/register" className={`${styles.pricingButton} ${styles.freeButton}`}>
            {t('pricing.free.cta')}
          </Link>
        </div>
        
        <div className={`${styles.pricingCard} ${styles.premium}`}>
          <div className={styles.popularTag}>{t('pricing.premium.tag')}</div>
          <h3>{t('pricing.premium.title')}</h3>
          <p className={styles.price}>{t('pricing.premium.price')}</p>
          <p className={styles.period}>{t('pricing.premium.period')}</p>
          
          <ul className={styles.features}>
            <li>{t('pricing.premium.features.subjects')}</li>
            <li>{t('pricing.premium.features.algorithm')}</li>
            <li>{t('pricing.premium.features.statistics')}</li>
            <li>{t('pricing.premium.features.calendar')}</li>
            <li>{t('pricing.premium.features.notifications')}</li>
            <li>{t('pricing.premium.features.support')}</li>
          </ul>
          
          <Link 
            to="/register?subscribe=premium" 
            className={`${styles.pricingButton} ${styles.premiumButton}`}
          >
            {t('pricing.premium.cta')}
          </Link>
        </div>
      </div>
    </section>
  );
};

export default PricingSection; 