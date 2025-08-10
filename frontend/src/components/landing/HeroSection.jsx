import React from "react";
import { Link } from "react-router-dom";
import { useTranslation } from 'react-i18next';
import styles from "../../styles/landing.module.css";

const HeroSection = () => {
  const { t, i18n } = useTranslation();

  // Définir la structure du slogan en fonction de la langue
  const getSloganStructure = () => {
    const isEnglish = i18n.language === 'en';
    
    if (isEnglish) {
      return (
        <>
          {t('hero.mainSlogan.turn')}{' '}
          <span className={styles.glowingText}>{t('hero.mainSlogan.learning')}</span>{' '}
          {t('hero.mainSlogan.into')}{' '}
          <span className={styles.highlightedText}>{t('hero.mainSlogan.visible')}</span>{' '}
          {t('hero.mainSlogan.progress')}
        </>
      );
    } else {
      return (
        <>
          {t('hero.mainSlogan.turn')}{' '}
          <span className={styles.glowingText}>{t('hero.mainSlogan.learning')}</span>{' '}
          {t('hero.mainSlogan.into')}{' '}
          {t('hero.mainSlogan.progress')}{' '}
          <span className={styles.highlightedText}>{t('hero.mainSlogan.visible')}</span>
        </>
      );
    }
  };

  return (
    <section className={styles.heroSection}>
      <div className={styles.heroContentCentered}>
        <div className={styles.mainSlogan}>
          <h1>
            {getSloganStructure()}
          </h1>
        </div>
        
        <div className={styles.subSlogans}>
          <div className={styles.subSloganItem}>
            <h3>{t('hero.subSlogans.visualize.title')}</h3>
            <p>{t('hero.subSlogans.visualize.description')}</p>
          </div>
          
          <div className={styles.subSloganItem}>
            <h3>{t('hero.subSlogans.learnSmarter.title')}</h3>
            <p>{t('hero.subSlogans.learnSmarter.description')}</p>
          </div>
          
          <div className={styles.subSloganItem}>
            <h3>{t('hero.subSlogans.neverForget.title')}</h3>
            <p>{t('hero.subSlogans.neverForget.description')}</p>
          </div>
        </div>
        
        <div className={styles.heroDescription}>
          <p>{t('hero.description')}</p>
        </div>
        
        <div className={styles.heroButtons}>
          <Link to="/register" className={styles.ctaButton}>
            {t('hero.buttons.startFree')}
          </Link>
          <a href="#scientific-back" className={styles.secondaryButton}>
            {t('hero.buttons.learnMore')}
          </a>
        </div>
      </div>
    </section>
  );
};

export default HeroSection; 