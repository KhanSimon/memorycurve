import React from "react";
import { useTranslation } from 'react-i18next';
import styles from "../../styles/landing.module.css";

const ScientificBackSection = ({ id }) => {
  const { t } = useTranslation();

  return (
    <section className={styles.scientificBackSection} id={id}>
      <h2>{t('scientific.title')}</h2>
      
      <div className={styles.scientificContent}>
        <div className={styles.scientificText}>
          <h3 style={{ marginBottom: '0.5rem' }}>{t('scientific.ebbinghaus.title')}</h3>
          <p>{t('scientific.ebbinghaus.description')}</p>
          
          <h3 style={{ marginTop: '2rem', marginBottom: '0.5rem' }}>{t('scientific.spacedRepetition.title')}</h3>
          <p>
            {t('scientific.spacedRepetition.description')} "<a href="https://www.researchgate.net/publication/15174960_Optimization_of_repetition_spacing_in_the_practice_of_learning" target="_blank" rel="noopener noreferrer">Optimization of repetition spacing in the practice of learning</a>".
          </p>
          
          <h3 style={{ marginTop: '2rem', marginBottom: '0.5rem' }}>{t('scientific.algorithm.title')}</h3>
          <p>{t('scientific.algorithm.description')}</p>
        </div>
        
        <div className={styles.scientificImage}>
          <img 
            src="/curve.png" 
            alt={t('scientific.image.alt')}
            className={styles.sectionImage}
          />
          <p className={styles.imageCaption}>
            {t('scientific.image.caption')}
          </p>
        </div>
      </div>
    </section>
  );
};

export default ScientificBackSection; 